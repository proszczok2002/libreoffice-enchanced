"""Exercise the Visual C++ UI without opening NVDA or running an installer."""

import ast
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock
from uuid import uuid4


SOURCE = Path(__file__).resolve().parents[1] / "addon/globalPlugins/libreofficeEnchanced/prerequisiteDialog.py"


class PrerequisiteUnavailable(ValueError):
    pass


class PrerequisiteDialogTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.profile = Path(directory.name)
        self.executable = self.profile / "portable" / "LibreOfficePortable.exe"
        self.result = SimpleNamespace(
            executable=self.executable, architecture="x64", missing=("VCRUNTIME140.dll", "MSVCP140.dll"),
        )
        self.detect = SimpleNamespace(
            registered_office=Mock(return_value=self.executable),
            inspect_office=Mock(return_value=self.result),
            PrerequisiteUnavailable=PrerequisiteUnavailable,
        )
        self.calls = []
        self.workers = []
        self.timer = Mock()
        self.file_dialog = MagicMock()
        self.file_dialog.__enter__.return_value = self.file_dialog
        self.file_dialog.ShowModal.return_value = 1
        self.file_dialog.GetPath.return_value = str(self.executable)
        self.wx = SimpleNamespace(
            FileDialog=Mock(return_value=self.file_dialog), FD_OPEN=1, FD_FILE_MUST_EXIST=2, ID_OK=1,
            CallAfter=lambda function, *arguments: self.calls.append(partial(function, *arguments)),
            CallLater=Mock(return_value=self.timer),
            Dialog=type("Dialog", (), {}), GetTopLevelWindows=Mock(return_value=[]),
        )
        self.gui = SimpleNamespace(mainFrame=Mock())
        self.ui = SimpleNamespace(message=Mock())
        self.prompt = Mock(return_value=False)
        self.open = Mock()
        self.installer = self.profile / "vc_redist.x64.exe"
        self.download = Mock(return_value=self.installer)
        dependencies = {
            "_": lambda value: value,
            "Path": Path,
            "partial": partial,
            "sha256": sha256,
            "json": json,
            "os": SimpleNamespace(startfile=self.open),
            "wx": self.wx,
            "Thread": lambda *, target, name, daemon: SimpleNamespace(start=lambda: self.workers.append(target)),
            "uuid4": uuid4,
            "ui": self.ui,
            "gui": self.gui,
            "log": Mock(),
            "prerequisites": self.detect,
            "show_message": self.prompt,
            "download_verified_installer": self.download,
            "write_json": lambda path, data: path.write_text(json.dumps(data), encoding="utf-8"),
        }
        module = ast.parse(SOURCE.read_text(encoding="utf-8"))
        module.body = [node for node in module.body if getattr(node, "name", "") == "PrerequisiteDialog"]
        exec(compile(module, str(SOURCE), "exec"), dependencies)
        self.new_dialog = dependencies["PrerequisiteDialog"]
        self.dialog = self.new_dialog(self.profile)

    def finish_work(self):
        self.workers.pop(0)()
        self.calls.pop(0)()

    def auto_check(self):
        self.dialog.start()
        delay, check, manual = self.wx.CallLater.call_args[0]
        self.assertGreater(delay, 0)
        check(manual)
        self.finish_work()

    def test_automatic_warning_is_persisted_and_deduplicated_for_the_loader_and_files(self):
        self.auto_check()
        self.prompt.assert_called_once()
        self.assertTrue(self.prompt.call_args[1]["confirm"])
        self.assertIn("VCRUNTIME140.dll", self.prompt.call_args[0][0])
        self.assertIn(str(self.executable), self.prompt.call_args[0][0])
        self.prompt.reset_mock()

        self.dialog = self.new_dialog(self.profile)
        self.result.missing = ("msvcp140.dll", "vcruntime140.dll", "msvcp140.dll")
        self.auto_check()
        self.prompt.assert_not_called()

        self.result.missing = ("MSVCP140.dll", "VCRUNTIME140_1.dll")
        self.auto_check()
        self.prompt.assert_called_once()

    def test_quiet_start_when_no_registered_installation_or_missing_files(self):
        self.detect.registered_office.return_value = None
        self.auto_check()
        self.detect.inspect_office.assert_not_called()
        self.prompt.assert_not_called()

        self.detect.registered_office.return_value = self.executable
        self.result.missing = ()
        self.auto_check()
        self.detect.inspect_office.assert_called_once_with(self.executable)
        self.prompt.assert_not_called()

    def test_startup_warning_waits_for_an_existing_modal_dialog(self):
        window = self.wx.Dialog()
        window.IsModal = Mock(return_value=True)
        self.wx.GetTopLevelWindows.return_value = [window]
        self.auto_check()
        self.prompt.assert_not_called()
        delay, notify, result, failed = self.wx.CallLater.call_args[0]
        self.assertGreater(delay, 0)
        self.assertIs(result, self.result)
        window.IsModal.return_value = False
        notify(result, failed, **self.wx.CallLater.call_args[1])
        self.prompt.assert_called_once()

    def test_manual_check_still_announces_a_previous_warning_and_can_be_declined(self):
        self.auto_check()
        self.prompt.reset_mock()
        self.dialog.check_installed()
        self.finish_work()
        self.prompt.assert_called_once()
        self.download.assert_not_called()
        self.open.assert_not_called()

    def test_manual_message_limits_healthy_result_to_visual_cpp(self):
        self.result.missing = ()
        self.dialog.check_installed()
        self.finish_work()
        self.assertIn("No missing Visual C++ runtime files", self.prompt.call_args[0][0])

    def test_portable_picker_passes_the_chosen_executable_without_launching_it(self):
        self.dialog.check_portable()
        self.wx.FileDialog.assert_called_once()
        self.assertEqual(self.wx.FileDialog.call_args[1]["style"], self.wx.FD_OPEN | self.wx.FD_FILE_MUST_EXIST)
        self.gui.mainFrame.prePopup.assert_called_once_with()
        self.gui.mainFrame.postPopup.assert_called_once_with()
        self.detect.inspect_office.assert_not_called()
        self.finish_work()
        self.detect.inspect_office.assert_called_once_with(self.executable)
        self.detect.registered_office.assert_not_called()
        self.open.assert_not_called()

    def test_cancel_portable_picker_does_not_inspect_or_download(self):
        self.file_dialog.ShowModal.return_value = 0
        self.dialog.check_portable()
        self.assertFalse(self.workers)
        self.detect.inspect_office.assert_not_called()
        self.download.assert_not_called()

    def test_approved_download_uses_a_private_destination_and_visible_open(self):
        self.prompt.return_value = True
        self.dialog.check_installed()
        self.finish_work()
        self.download.assert_not_called()
        self.open.assert_not_called()
        self.finish_work()
        architecture, destination = self.download.call_args[0]
        self.assertEqual(architecture, "x64")
        self.assertEqual(destination.parent, self.profile / "libreofficeEnchanced-installers")
        self.assertRegex(destination.name, "^[0-9a-f]{32}$")
        self.open.assert_called_once_with(str(self.installer), "open")

    def test_failed_signature_or_download_never_launches_anything(self):
        self.prompt.return_value = True
        self.download.side_effect = OSError("Untrusted signature")
        self.dialog.check_installed()
        self.finish_work()
        self.finish_work()
        self.open.assert_not_called()
        self.assertTrue(self.prompt.call_args[1]["error"])
        self.assertIn("download or verify", self.prompt.call_args[0][0])

    def test_open_failure_names_the_retained_verified_file(self):
        self.prompt.return_value = True
        self.open.side_effect = OSError("Launch blocked")
        self.dialog.check_installed()
        self.finish_work()
        self.finish_work()
        self.assertTrue(self.prompt.call_args[1]["error"])
        self.assertIn(str(self.installer), self.prompt.call_args[0][0])

    def test_ambiguous_runtime_is_not_reported_as_missing(self):
        self.detect.inspect_office.side_effect = PrerequisiteUnavailable("Unknown executable")
        self.dialog.check_portable()
        self.finish_work()
        self.assertTrue(self.prompt.call_args[1]["error"])
        self.assertNotIn("confirm", self.prompt.call_args[1])
        self.download.assert_not_called()

    def test_close_stops_startup_and_suppresses_a_queued_installer_open(self):
        self.dialog.start()
        self.prompt.return_value = True
        self.dialog.check_installed()
        self.finish_work()
        self.workers.pop(0)()
        self.dialog.close()
        self.calls.pop(0)()
        self.timer.Stop.assert_called_once()
        self.open.assert_not_called()


if __name__ == "__main__":
    unittest.main()
