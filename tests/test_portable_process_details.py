"""Verify process discovery in older NVDA builds that omit psutil."""

from contextlib import contextmanager
import importlib
from pathlib import Path
import subprocess
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch


SOURCE = Path(__file__).resolve().parents[1] / "addon/appModules/libreofficeEnchanced"


@contextmanager
def portable_module(psutil):
    package = ModuleType("test_portable_runtime")
    package.__path__ = [str(SOURCE)]
    with patch.dict(sys.modules, {"psutil": psutil, package.__name__: package}):
        yield importlib.import_module(package.__name__ + ".portable")


class ProcessDiscoveryTests(unittest.TestCase):
    def test_preserves_the_exact_profile_and_blocks_com_for_a_second_office_process(self):
        with portable_module(None) as portable:
            fallback = importlib.import_module(portable.__package__ + ".windowsProcesses")
            profile = ("-env:UserInstallation=file:///C:/Test%20Profile", "-env:INIFILENAME=C:/Test profile/LO.ini")
            program = Path(r"C:\LibreOffice Portable\App\libreoffice\program")
            command_line = (str(program / "soffice.bin"), "--writer", *profile, "example.docx")
            with patch.object(fallback, "process_details", return_value=(command_line[0], command_line, 2)) as discover:
                launcher, bootstrap, only_instance = portable.process_launch_info(617)
            discover.assert_called_once_with(617)
            self.assertEqual(launcher, program / "soffice.exe")
            self.assertEqual(bootstrap, profile)
            self.assertFalse(only_instance)

    def test_missing_process_details_do_not_impersonate_a_default_profile(self):
        with portable_module(None) as portable:
            fallback = importlib.import_module(portable.__package__ + ".windowsProcesses")
            with patch.object(fallback, "process_details", side_effect=OSError("Process exited")):
                with self.assertRaises(OSError):
                    portable.process_launch_info(617)

    def test_bundled_psutil_still_handles_process_discovery(self):
        program = Path(r"C:\Program Files\LibreOffice\program")
        exe = str(program / "soffice.bin")
        process = SimpleNamespace(exe=lambda: exe, cmdline=lambda: [exe, "--writer"])
        peer = SimpleNamespace(info={"name": "SOFFICE.BIN"})
        psutil = SimpleNamespace(Process=Mock(return_value=process), process_iter=Mock(return_value=[peer]))
        with portable_module(psutil) as portable:
            self.assertEqual(portable.process_launch_info(617), (program / "soffice.exe", (), True))
            self.assertNotIn(portable.__package__ + ".windowsProcesses", sys.modules)
        psutil.Process.assert_called_once_with(617)

    def test_native_api_reads_an_isolated_child_and_preserves_windows_quoting(self):
        read_child_image = (
            "import ctypes, sys; "
            "path = ctypes.create_unicode_buffer(32768); "
            "assert ctypes.windll.kernel32.GetModuleFileNameW(None, path, len(path)); "
            "sys.stdout.buffer.write(path.value.encode('utf-8') + b'\\n'); "
            "sys.stdout.flush(); "
            "sys.stdin.buffer.read(1)"
        )
        fixture = [
            sys.executable, "-B", "-c", read_child_image,
            "-env:UserInstallation=file:///C:/Test%20Profile",
            "-env:INIFILENAME=C:/Test profile/za\u017c\u00f3\u0142\u0107.ini",
            'embedded "quotes" and trailing\\',
        ]
        with portable_module(None) as portable:
            with subprocess.Popen(
                fixture, stdin=subprocess.PIPE, stdout=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW,
            ) as process:
                try:
                    expected_image = process.stdout.readline().decode("utf-8").rstrip("\r\n")
                    image, argv, _peers = portable._process_details(process.pid)
                    # Windows Store aliases can resolve to a different native executable.
                    self.assertTrue(Path(image).samefile(expected_image))
                    self.assertEqual(argv[1:], tuple(fixture[1:]))
                    self.assertIsNone(process.poll())
                finally:
                    process.communicate(input=b"q", timeout=5)
