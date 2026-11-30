"""Inspect the Visual C++ v14 dependencies of a LibreOffice program directory."""

import ctypes
from ctypes import wintypes
from dataclasses import dataclass
import mmap
import os
from pathlib import Path
import stat
import struct
import sys
from typing import Optional, Tuple
import winreg


class PrerequisiteUnavailable(RuntimeError):
    """The installation, image or Windows runtime location could not be verified."""


@dataclass(frozen=True)
class PrerequisiteResult:
    executable: Path
    architecture: str
    missing: Tuple[str, ...]


_X86 = 0x014C
_X64 = 0x8664
_ARM64 = 0xAA64
_ARM64EC = 0xA641
_ARM64X = 0xA64E
_ARCHITECTURES = {_X86: "x86", _X64: "x64", _ARM64: "arm64"}
_VC_RUNTIME = {
    name.lower(): name
    for name in (
        "MSVCP140.dll", "VCRUNTIME140.dll", "VCRUNTIME140_1.dll",
        "MSVCP140_1.dll", "MSVCP140_2.dll", "MSVCP140_ATOMIC_WAIT.dll", "MSVCP140_CODECVT_IDS.dll",
        "VCRUNTIME140_THREADS.dll", "CONCRT140.dll", "VCOMP140.dll",
    )
}
_LAUNCHER = "soffice.exe"


def _registered_values():
    keys = (
        (r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\soffice.exe", False),
        (r"SOFTWARE\LibreOffice\UNO\InstallPath", True),
    )
    for key, is_directory in keys:
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
                try:
                    with winreg.OpenKey(hive, key, 0, winreg.KEY_READ | view) as handle:
                        value, kind = winreg.QueryValueEx(handle, "")
                except OSError:
                    continue
                if kind in (winreg.REG_SZ, winreg.REG_EXPAND_SZ) and isinstance(value, str):
                    path = Path(os.path.expandvars(value.strip().strip('"')))
                    yield path / _LAUNCHER if is_directory else path


def registered_office() -> Optional[Path]:
    """Find a registered Windows installation or a standard Program Files copy."""
    paths = (
        Path(directory) / "LibreOffice" / "program" / _LAUNCHER
        for variable in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)")
        for directory in (os.environ.get(variable),) if directory
    )
    for candidates in (_registered_values(), paths):
        for path in candidates:
            if not path.is_absolute() or path.name.casefold() != _LAUNCHER:
                continue
            try:
                if _present_file(path):
                    return path
            except PrerequisiteUnavailable:
                continue
    return None


def _present_file(path):
    try:
        mode = path.stat().st_mode
    except FileNotFoundError:
        return False
    except OSError as error:
        raise PrerequisiteUnavailable(f"Could not read {path}") from error
    if not stat.S_ISREG(mode):
        raise PrerequisiteUnavailable(f"Expected a file at {path}")
    return True


def _launcher_path(executable):
    name = executable.name.casefold()
    if not executable.is_absolute() or not _present_file(executable):
        raise PrerequisiteUnavailable("The selected LibreOffice program does not exist")
    if name == "libreofficeportable.exe":
        return executable.parent / "App" / "libreoffice" / "program" / _LAUNCHER
    if name in (_LAUNCHER, "soffice.bin", "soffice.com"):
        return executable.with_name(_LAUNCHER)
    raise PrerequisiteUnavailable("Select soffice.exe or LibreOfficePortable.exe")


def _pe_imports(data, header_size, sections, import_rva, import_size):
    def map_rva(rva, length):
        if rva < header_size and rva + length <= min(header_size, len(data)):
            return rva, min(header_size, len(data))
        for address, size, start in sections:
            offset = rva - address
            if 0 <= offset < size and offset + length <= size and start + offset + length <= len(data):
                return start + offset, min(start + size, len(data))
        raise ValueError("PE address outside file data")

    names = []
    descriptor = struct.Struct("<IIIII")
    for index in range(0, import_size - descriptor.size + 1, descriptor.size):
        offset, _end = map_rva(import_rva + index, descriptor.size)
        values = descriptor.unpack_from(data, offset)
        if not any(values):
            return tuple(names)
        if not values[3]:
            raise ValueError("PE import without a library name")
        start, end = map_rva(values[3], 1)
        terminator = data.find(b"\0", start, min(end, start + 260))
        if terminator <= start:
            raise ValueError("Unterminated PE library name")
        name = data[start:terminator].decode("ascii").lower()
        if any(char in name for char in "\\/:") or name in (".", ".."):
            raise ValueError("PE import is not a library basename")
        names.append(name)
    raise ValueError("Unterminated PE import table")


def _read_pe(path, *, imports=False):
    """Read the machine and, optionally, the ordinary import table without loading the image."""
    try:
        with path.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
            pe = struct.unpack_from("<I", data, 0x3C)[0]
            if data[:2] != b"MZ" or data[pe:pe + 4] != b"PE\0\0":
                raise ValueError("Invalid PE signature")
            machine, section_count = struct.unpack_from("<HH", data, pe + 4)
            optional_size, characteristics = struct.unpack_from("<HH", data, pe + 20)
            optional = pe + 24
            magic = struct.unpack_from("<H", data, optional)[0]
            metadata_length = {0x10B: 96, 0x20B: 112}[magic]
            if machine not in (*_ARCHITECTURES, _ARM64EC, _ARM64X) or (machine == _X86) != (magic == 0x10B):
                raise ValueError("Unsupported PE machine or format")
            if not characteristics & 0x0002:
                raise ValueError("This PE image cannot be executed")
            if not 0 < section_count <= 96 or optional + optional_size + section_count * 40 > len(data):
                raise ValueError("Incomplete PE section headers")
            if optional_size < metadata_length:
                raise ValueError("Incomplete PE optional header")
            if not imports:
                return machine, bool(characteristics & 0x2000), ()
            directory_count = struct.unpack_from("<I", data, optional + metadata_length - 4)[0]
            if directory_count <= 1:
                return machine, bool(characteristics & 0x2000), ()
            if optional_size < metadata_length + 16:
                raise ValueError("Incomplete PE data directories")
            import_rva, import_size = struct.unpack_from("<II", data, optional + metadata_length + 8)
            if not import_rva and not import_size:
                return machine, bool(characteristics & 0x2000), ()
            if not import_rva or not 20 <= import_size <= 20 * 4096:
                raise ValueError("Invalid PE import directory")
            sections = tuple(
                struct.unpack_from("<III", data, optional + optional_size + index * 40 + 12)
                for index in range(section_count)
            )
            header_size = struct.unpack_from("<I", data, optional + 60)[0]
            return machine, bool(characteristics & 0x2000), _pe_imports(data, header_size, sections, import_rva, import_size)
    except (OSError, ValueError, OverflowError, KeyError, struct.error) as error:
        raise PrerequisiteUnavailable(f"Could not verify the PE image {path}") from error


def _native_machine(kernel):
    try:
        query = kernel.IsWow64Process2
    except AttributeError:
        # Windows 10 predating IsWow64Process2 ran on x86 and x64.
        class SystemInfo(ctypes.Structure):
            _fields_ = (
                ("processor", wintypes.WORD), ("reserved", wintypes.WORD), ("page_size", wintypes.DWORD),
                ("minimum", ctypes.c_void_p), ("maximum", ctypes.c_void_p), ("mask", ctypes.c_size_t),
                ("processors", wintypes.DWORD), ("type", wintypes.DWORD), ("granularity", wintypes.DWORD),
                ("level", wintypes.WORD), ("revision", wintypes.WORD),
            )

        info = SystemInfo()
        kernel.GetNativeSystemInfo(ctypes.byref(info))
        return {0: _X86, 9: _X64}.get(info.processor)
    query.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.USHORT), ctypes.POINTER(wintypes.USHORT))
    query.restype = wintypes.BOOL
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    process, native = wintypes.USHORT(), wintypes.USHORT()
    if not query(kernel.GetCurrentProcess(), ctypes.byref(process), ctypes.byref(native)):
        raise PrerequisiteUnavailable("Windows could not identify the native system architecture")
    return native.value


def _windows_path(query, *args):
    query.argtypes = (wintypes.LPWSTR, wintypes.UINT) + (wintypes.WORD,) * len(args)
    query.restype = wintypes.UINT
    buffer = ctypes.create_unicode_buffer(260)
    size = query(buffer, len(buffer), *args)
    if len(buffer) <= size < 32767:
        buffer = ctypes.create_unicode_buffer(size + 1)
        size = query(buffer, len(buffer), *args)
    path = Path(buffer.value)
    if not 0 < size < len(buffer) or not path.is_absolute():
        raise PrerequisiteUnavailable("Windows could not identify the runtime directory")
    return path


def _system_directory(machine):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    native = _native_machine(kernel)
    supported = {
        _X86: {_X86},
        _X64: {_X86, _X64},
        _ARM64: {_X86, _X64, _ARM64},
    }
    if machine not in supported.get(native, ()):
        raise PrerequisiteUnavailable("This LibreOffice architecture cannot be verified on this Windows system")
    if native == _ARM64 and machine == _X64 and sys.getwindowsversion().build < 22000:
        raise PrerequisiteUnavailable("Windows 11 is required to verify x64 emulation on ARM64")
    if machine == _X86 and native != _X86:
        try:
            wow64 = ctypes.WinDLL("api-ms-win-core-wow64-l1-1-1.dll", use_last_error=True)
            query = wow64.GetSystemWow64Directory2W
        except (OSError, AttributeError):
            return _windows_path(kernel.GetSystemWow64DirectoryW)
        return _windows_path(query, _X86)
    root = _windows_path(kernel.GetSystemWindowsDirectoryW)
    redirected = ctypes.sizeof(ctypes.c_void_p) == 4 and native != _X86
    return root / ("Sysnative" if redirected else "System32")


def _fits_machine(binary, application):
    if binary == application:
        return True
    hybrid = (
        binary == _ARM64X and application in (_ARM64, _X64)
        or binary == _ARM64EC and application == _X64
    )
    return hybrid and _native_machine(ctypes.WinDLL("kernel32", use_last_error=True)) == _ARM64


def _required_runtime(launcher, machine):
    pending = [launcher, launcher.with_name("soffice.bin")]
    seen = set()
    required = set()
    while pending:
        path = pending.pop()
        name = path.name.casefold()
        if name in seen:
            continue
        seen.add(name)
        binary, is_dll, imports = _read_pe(path, imports=True)
        if not _fits_machine(binary, machine) or (name.endswith(".dll") and not is_dll):
            raise PrerequisiteUnavailable(f"Conflicting image in the LibreOffice program directory: {path}")
        required.update(dep for dep in imports if dep in _VC_RUNTIME)
        for dep in imports:
            if dep.endswith(".dll") and dep not in seen:
                candidate = launcher.with_name(dep)
                if _present_file(candidate):
                    pending.append(candidate)
    if not required:
        raise PrerequisiteUnavailable("No supported Visual C++ v14 imports in this LibreOffice build")
    return required, seen


def inspect_office(executable: Path) -> PrerequisiteResult:
    """Check statically imported v14 DLLs in the program and Windows runtime directories.

    The result covers file presence and PE machine type. It cannot attest to
    export versions or libraries loaded later by an individual LibreOffice feature.
    """
    launcher = _launcher_path(executable)
    machine, is_dll, _imports = _read_pe(launcher)
    if machine not in _ARCHITECTURES or is_dll:
        raise PrerequisiteUnavailable("Unsupported LibreOffice launcher architecture or image")
    required, local = _required_runtime(launcher, machine)
    system = _system_directory(machine)
    missing = []
    for name, label in _VC_RUNTIME.items():
        if name not in required or name in local:
            continue
        candidate = system / label
        if not _present_file(candidate):
            missing.append(label)
            continue
        binary, is_dll, _imports = _read_pe(candidate)
        if not is_dll or not _fits_machine(binary, machine):
            raise PrerequisiteUnavailable(f"Could not verify compatibility of the system runtime {candidate}")
    return PrerequisiteResult(launcher, _ARCHITECTURES[machine], tuple(missing))

