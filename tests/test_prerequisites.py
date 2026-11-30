"""Verify the Windows Visual C++ detector without loading any of the fixture DLLs."""
import importlib.util
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "addon/globalPlugins/libreofficeEnchanced/prerequisites.py"
SPEC = importlib.util.spec_from_file_location("lo_prerequisite_test", SOURCE)
prerequisites = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = prerequisites
SPEC.loader.exec_module(prerequisites)

X86 = 0x014C
X64 = 0x8664
ARM64 = 0xAA64


def write_pe(path, machine, imports=(), *, dll=False):
    """Write a minimal binary image header and optional ordinary import section."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = bytearray(0x600)
    pe = 0x80
    optional = pe + 24
    metadata = 96 if machine == X86 else 112
    optional_size = metadata + 16 * 8
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, pe)
    data[pe:pe + 4] = b"PE\0\0"
    struct.pack_into("<HH", data, pe + 4, machine, 1)
    struct.pack_into("<HH", data, pe + 20, optional_size, 0x0002 | (0x2000 if dll else 0))
    struct.pack_into("<H", data, optional, 0x10B if machine == X86 else 0x20B)
    struct.pack_into("<I", data, optional + 60, 0x200)
    struct.pack_into("<I", data, optional + metadata - 4, 16)
    struct.pack_into("<III", data, optional + optional_size + 12, 0x1000, 0x400, 0x200)
    if imports:
        struct.pack_into("<II", data, optional + metadata + 8, 0x1000, (len(imports) + 1) * 20)
    name_offset = 0x320
    for index, name in enumerate(imports):
        struct.pack_into("<I", data, 0x200 + index * 20 + 12, 0x1000 + name_offset - 0x200)
        encoded = name.encode("ascii") + b"\0"
        data[name_offset:name_offset + len(encoded)] = encoded
        name_offset += len(encoded)
    path.write_bytes(data)


class PrerequisiteTests(unittest.TestCase):
    def setUp(self):
        fixture = TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.program = self.root / "program"
        self.system = self.root / "system"
        self.launcher = self.program / "soffice.exe"

    def build(self, architecture, *, launcher=("MSVCP140.dll",), binary=("VCRUNTIME140.dll",)):
        write_pe(self.launcher, architecture, launcher)
        write_pe(self.launcher.with_name("soffice.bin"), architecture, binary)

    def inspect(self, executable=None):
        with patch.object(prerequisites, "_system_directory", return_value=self.system):
            return prerequisites.inspect_office(executable if executable is not None else self.launcher)

    def test_includes_only_runtime_dependencies_imported_by_the_installation(self):
        self.build(X86)
        write_pe(self.system / "MSVCP140.dll", X86, dll=True)
        result = self.inspect()
        self.assertEqual(result.architecture, "x86")
        self.assertEqual(result.missing, ("VCRUNTIME140.dll",))

    def test_resolves_static_transitive_imports_and_correct_app_local_runtime(self):
        self.build(X64, binary=("mergedlo.dll", "VCRUNTIME140.dll"))
        write_pe(self.program / "mergedlo.dll", X64, ("VCRUNTIME140_1.dll", "MSVCP140_2.dll"), dll=True)
        write_pe(self.program / "MSVCP140.dll", X64, dll=True)
        write_pe(self.system / "VCRUNTIME140.dll", X64, dll=True)
        self.assertEqual(self.inspect().missing, ("VCRUNTIME140_1.dll", "MSVCP140_2.dll"))

    def test_runtime_import_cycle_does_not_repeat_checks(self):
        self.build(X64, binary=("shared.dll",))
        write_pe(self.program / "shared.dll", X64, ("mergedlo.dll", "MSVCP140.dll"), dll=True)
        write_pe(self.program / "mergedlo.dll", X64, ("shared.dll", "MSVCP140.dll"), dll=True)
        self.assertEqual(self.inspect().missing, ("MSVCP140.dll",))

    def test_picks_portable_engine_architecture_instead_of_launcher_architecture(self):
        portable = self.root / "LibreOfficePortable.exe"
        write_pe(portable, X86)
        self.program = portable.parent / "App" / "libreoffice" / "program"
        self.launcher = self.program / "soffice.exe"
        self.build(ARM64)
        write_pe(self.program / "MSVCP140.dll", ARM64, dll=True)
        write_pe(self.system / "VCRUNTIME140.dll", ARM64, dll=True)
        result = self.inspect(portable)
        self.assertEqual(result, prerequisites.PrerequisiteResult(self.launcher, "arm64", ()))

    def test_does_not_guess_a_missing_portable_engine(self):
        portable = self.root / "LibreOfficePortable.exe"
        write_pe(portable, X86)
        self.build(X64)
        with self.assertRaises(prerequisites.PrerequisiteUnavailable):
            self.inspect(portable)

    def test_accepts_startup_program_image_reported_by_nvda(self):
        self.build(X64)
        result = self.inspect(self.launcher.with_name("soffice.bin"))
        self.assertEqual(result.executable, self.launcher)

    def test_unrelated_executable_is_rejected(self):
        unrelated = self.root / "different.exe"
        write_pe(unrelated, X64)
        with self.assertRaises(prerequisites.PrerequisiteUnavailable):
            self.inspect(unrelated)

    def test_corrupt_or_incomplete_program_is_not_reported_as_missing_runtime(self):
        self.build(X64)
        self.launcher.with_name("soffice.bin").write_bytes(b"not a valid PE file")
        with self.assertRaises(prerequisites.PrerequisiteUnavailable):
            self.inspect()

    def test_rejects_an_unterminated_import_name(self):
        self.build(X64)
        data = bytearray(self.launcher.read_bytes())
        data[0x320:0x320 + 260] = b"X" * 260
        self.launcher.write_bytes(data)
        with self.assertRaises(prerequisites.PrerequisiteUnavailable):
            self.inspect()

    def test_conflicting_app_local_dll_is_not_masked_by_correct_system_copy(self):
        self.build(X64)
        write_pe(self.program / "MSVCP140.dll", X86, dll=True)
        write_pe(self.system / "MSVCP140.dll", X64, dll=True)
        with self.assertRaisesRegex(prerequisites.PrerequisiteUnavailable, "Conflicting image"):
            self.inspect()

    def test_wrong_system_dll_is_not_reported_as_valid_or_repairable_by_installation(self):
        self.build(X64)
        write_pe(self.system / "MSVCP140.dll", X86, dll=True)
        with self.assertRaisesRegex(prerequisites.PrerequisiteUnavailable, "system runtime"):
            self.inspect()

    def test_does_not_report_no_missing_runtime_without_relevant_imports(self):
        self.build(X64, launcher=("KERNEL32.dll",), binary=("NTDLL.dll",))
        with self.assertRaisesRegex(prerequisites.PrerequisiteUnavailable, "No supported Visual C"):
            self.inspect()

    def test_installation_discovery_prefers_registered_live_copy(self):
        self.build(X64)
        with patch.object(prerequisites, "_registered_values", return_value=iter((
            self.root / "missing" / "soffice.exe", self.launcher,
        ))):
            self.assertEqual(prerequisites.registered_office(), self.launcher)

    def test_installation_discovery_uses_only_standard_fallback_path(self):
        expected = self.root / "LibreOffice" / "program" / "soffice.exe"
        write_pe(expected, X64)
        with patch.object(prerequisites, "_registered_values", return_value=iter(())):
            with patch.dict(prerequisites.os.environ, {"ProgramW6432": str(self.root)}, clear=True):
                self.assertEqual(prerequisites.registered_office(), expected)

    def test_x86_nvda_uses_sysnative_for_an_x64_engine(self):
        windows = Path(r"C:\WINDOWS")
        with patch.object(prerequisites, "_native_machine", return_value=X64):
            with patch.object(prerequisites, "_windows_path", return_value=windows):
                with patch.object(prerequisites.ctypes, "sizeof", return_value=4):
                    self.assertEqual(prerequisites._system_directory(X64), windows / "Sysnative")

    def test_native_windows_uses_system32_for_matching_engine(self):
        windows = Path(r"C:\WINDOWS")
        with patch.object(prerequisites, "_native_machine", return_value=X64):
            with patch.object(prerequisites, "_windows_path", return_value=windows):
                with patch.object(prerequisites.ctypes, "sizeof", return_value=8):
                    self.assertEqual(prerequisites._system_directory(X64), windows / "System32")

    def test_arm64x_runtime_can_match_both_64_bit_engine_types(self):
        with patch.object(prerequisites, "_native_machine", return_value=ARM64):
            self.assertTrue(prerequisites._fits_machine(0xA64E, X64))
            self.assertTrue(prerequisites._fits_machine(0xA64E, ARM64))
            self.assertFalse(prerequisites._fits_machine(0xA64E, X86))
        with patch.object(prerequisites, "_native_machine", return_value=X64):
            self.assertFalse(prerequisites._fits_machine(0xA64E, X64))

    def test_windows_10_arm64_cannot_verify_x64_emulation(self):
        with patch.object(prerequisites, "_native_machine", return_value=ARM64):
            with patch.object(prerequisites.sys, "getwindowsversion", return_value=SimpleNamespace(build=19045)):
                with self.assertRaises(prerequisites.PrerequisiteUnavailable):
                    prerequisites._system_directory(X64)


if __name__ == "__main__":
    unittest.main()

