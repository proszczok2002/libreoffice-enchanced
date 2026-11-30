"""Read process information when NVDA does not bundle psutil."""

import ctypes
from ctypes import wintypes


_kernel = ctypes.WinDLL("kernel32", use_last_error=True)
_ntdll = ctypes.WinDLL("ntdll")
_shell = ctypes.WinDLL("shell32", use_last_error=True)
_INVALID_HANDLE = ctypes.c_void_p(-1).value
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_PROCESS_COMMAND_LINE_INFORMATION = 60
_TH32CS_SNAPPROCESS = 0x00000002
_ERROR_NO_MORE_FILES = 18
_MAX_IMAGE_PATH = 32768


class _UnicodeString(ctypes.Structure):
    _fields_ = (
        ("length", wintypes.USHORT),
        ("capacity", wintypes.USHORT),
        ("buffer", ctypes.c_void_p),
    )


class _ProcessEntry(ctypes.Structure):
    _fields_ = (
        ("size", wintypes.DWORD),
        ("usage", wintypes.DWORD),
        ("process_id", wintypes.DWORD),
        ("default_heap", ctypes.c_size_t),
        ("module_id", wintypes.DWORD),
        ("threads", wintypes.DWORD),
        ("parent_id", wintypes.DWORD),
        ("priority", wintypes.LONG),
        ("flags", wintypes.DWORD),
        ("image", wintypes.WCHAR * wintypes.MAX_PATH),
    )


def _api(library, name, result, *parameters):
    function = getattr(library, name)
    function.restype = result
    function.argtypes = parameters
    return function


_open_process = _api(
    _kernel, "OpenProcess", wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD,
)
_close_handle = _api(_kernel, "CloseHandle", wintypes.BOOL, wintypes.HANDLE)
_image_name = _api(
    _kernel, "QueryFullProcessImageNameW", wintypes.BOOL,
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD),
)
_process_information = _api(
    _ntdll, "NtQueryInformationProcess", wintypes.LONG, wintypes.HANDLE, wintypes.ULONG,
    wintypes.LPVOID, wintypes.ULONG, ctypes.POINTER(wintypes.ULONG),
)
_parse_command_line = _api(
    _shell, "CommandLineToArgvW", ctypes.POINTER(wintypes.LPWSTR),
    wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_int),
)
_local_free = _api(_kernel, "LocalFree", wintypes.HLOCAL, wintypes.HLOCAL)
_snapshot = _api(_kernel, "CreateToolhelp32Snapshot", wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD)
_first_process = _api(
    _kernel, "Process32FirstW", wintypes.BOOL, wintypes.HANDLE, ctypes.POINTER(_ProcessEntry),
)
_next_process = _api(
    _kernel, "Process32NextW", wintypes.BOOL, wintypes.HANDLE, ctypes.POINTER(_ProcessEntry),
)


def _process_arguments(process):
    # The result uses the caller's pointer width, including for a 32-bit NVDA
    # reading a 64-bit LibreOffice. The UTF-16 string follows its header.
    header_size = ctypes.sizeof(_UnicodeString)
    storage = ctypes.create_string_buffer(header_size + 65536)
    status = _process_information(process, _PROCESS_COMMAND_LINE_INFORMATION, storage, len(storage), None)
    if status < 0:
        raise OSError("Could not read the process command line (NTSTATUS 0x{:08x})".format(status & 0xffffffff))
    command = _UnicodeString.from_buffer(storage)
    base = ctypes.addressof(storage)
    if (
        not command.buffer or not command.length or command.length % 2
        or not base + header_size <= command.buffer <= base + len(storage) - command.length
    ):
        raise OSError("Windows returned an invalid process command line")
    line = ctypes.wstring_at(command.buffer, command.length // 2)
    if not line or "\0" in line:
        raise OSError("Windows returned an invalid process command line")
    count = ctypes.c_int()
    argv = _parse_command_line(line, ctypes.byref(count))
    if not argv:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return tuple(argv[index] for index in range(count.value))
    finally:
        _local_free(ctypes.cast(argv, wintypes.HLOCAL))


def _count_office_processes():
    snapshot = _snapshot(_TH32CS_SNAPPROCESS, 0)
    if snapshot == _INVALID_HANDLE:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        entry = _ProcessEntry()
        entry.size = ctypes.sizeof(entry)
        count = 0
        found = _first_process(snapshot, ctypes.byref(entry))
        while found:
            if entry.image.lower() == "soffice.bin":
                count += 1
                if count == 2:
                    return count
            found = _next_process(snapshot, ctypes.byref(entry))
        error = ctypes.get_last_error()
        if error != _ERROR_NO_MORE_FILES:
            raise ctypes.WinError(error)
        return count
    finally:
        _close_handle(snapshot)


def process_details(pid):
    process = _open_process(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not process:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        path = ctypes.create_unicode_buffer(_MAX_IMAGE_PATH)
        size = wintypes.DWORD(len(path))
        if not _image_name(process, 0, path, ctypes.byref(size)):
            raise ctypes.WinError(ctypes.get_last_error())
        return path.value, _process_arguments(process), _count_office_processes()
    finally:
        _close_handle(process)
