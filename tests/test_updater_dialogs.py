"""Check the Windows warning calls around update prompts without starting NVDA."""

import ast
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock, patch


SOURCE = Path(__file__).resolve().parents[1] / "addon/globalPlugins/libreofficeEnchanced/updater.py"


class UpdateWarningSoundTest(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.release = SimpleNamespace(version="1.1.6", notes="")
        self.dialog = MagicMock()
        self.dialog.GetWindowStyleFlag.return_value = 0
        self.dialog.ShowModal.side_effect = lambda: self.events.append("prompt") or "no"
        self.constructor = MagicMock()
        self.constructor.return_value.__enter__.return_value = self.dialog
        self.beep = Mock(side_effect=lambda sound: self.events.append(("sound", sound)))
        self.log = Mock()
        self.install = ModuleType("addonStore.install")
        self.install.installAddon = Mock(side_effect=lambda path: self.events.append("installed"))
        store = ModuleType("addonStore")
        store.__path__ = []
        loaded = patch.dict(sys.modules, {"addonStore": store, "addonStore.install": self.install})
        loaded.start()
        self.addCleanup(loaded.stop)
        definitions = ast.parse(SOURCE.read_text(encoding="utf-8"))
        names = {"Updater", "show_message", "_play_update_sound"}
        definitions.body = [node for node in definitions.body if getattr(node, "name", "") in names]
        namespace = {
            "_": lambda text: text,
            "gui": SimpleNamespace(mainFrame=Mock()),
            "DialogType": SimpleNamespace(STANDARD="standard", ERROR="error"),
            "DefaultButtonSet": SimpleNamespace(YES_NO=SimpleNamespace(value=("yes", "no"))),
            "DefaultButton": SimpleNamespace(OK=SimpleNamespace(value="ok")),
            "ReturnCode": SimpleNamespace(YES="yes", NO="no"),
            "MessageDialog": self.constructor,
            "winsound": SimpleNamespace(MessageBeep=self.beep, MB_ICONEXCLAMATION=48, MB_ICONASTERISK=64),
            "ui": SimpleNamespace(message=lambda text: self.events.append(text)),
            "wx": SimpleNamespace(STAY_ON_TOP=1, CallAfter=Mock()),
            "log": self.log,
            "TemporaryDirectory": TemporaryDirectory,
            "Path": Path,
            "core": SimpleNamespace(restart=Mock()),
            "addonHandler": SimpleNamespace(AddonBundle=lambda _: SimpleNamespace(
                manifest={"name": "libreoffice enchanced", "version": self.release.version},
            )),
        }
        exec(compile(definitions, str(SOURCE), "exec"), namespace)
        self.updater = object.__new__(namespace["Updater"])
        self.updater._name = "libreoffice enchanced"
        self.updater._version = "1.1.5"
        self.updater._closed = False
        self.updater._busy = True
        self.updater._offered = None
        self.updater._pending_restart = False
        self.updater._error = Mock()
        self.updater._run = Mock()
        self.updater._stop_timer = Mock()

    def test_update_offer_plays_one_warning_before_confirmation(self):
        self.updater._checked(self.release, False, True)
        self.assertEqual(self.events, [("sound", 48), "prompt"])
        self.dialog.setDefaultFocus.assert_called_once_with("no")

    def test_manual_check_plays_one_sound_at_the_up_to_date_result(self):
        self.updater._busy = False
        self.updater.check(manual=True)
        self.assertEqual(self.events, [])
        self.updater._checked(None, False, True)
        self.assertEqual(self.events, [("sound", 64), "prompt"])
        self.assertEqual(self.constructor.call_args.args[1], "No updates available. You have the latest version.")
        self.updater._run.assert_called_once()

    def test_automatic_check_is_silent_when_current_or_offer_is_suppressed(self):
        self.updater._busy = False
        self.updater.check()
        self.updater._checked(None, False, False)
        self.updater._offered = self.release.version
        self.updater._checked(self.release, False, False)
        self.assertEqual(self.events, [])
        self.beep.assert_not_called()

    def test_downloading_plays_information_when_offer_is_accepted(self):
        self.dialog.ShowModal.side_effect = lambda: self.events.append("prompt") or "yes"
        self.updater._checked(self.release, False, True)
        self.assertEqual(self.events, [
            ("sound", 48), "prompt", ("sound", 64), "Downloading version 1.1.6.",
        ])
        self.updater._run.assert_called_once()

    def test_busy_and_restart_reminders_play_only_on_manual_check(self):
        self.updater._busy = True
        self.updater.check()
        self.updater.check(manual=True)
        self.updater._pending_restart = True
        self.updater.check()
        self.updater.check(manual=True)
        self.assertEqual(self.events, [
            ("sound", 64), "An update operation is already running.",
            ("sound", 48), "Restart NVDA to finish installing the update.",
        ])

    def test_warning_after_successful_install_before_restart_prompt(self):
        self.updater._downloaded(self.release, b"verified package", False)
        self.assertEqual(self.events, ["installed", ("sound", 48), "prompt"])
        self.assertTrue(self.updater._pending_restart)
        self.dialog.setDefaultFocus.assert_called_once_with("no")

    def test_no_warning_after_download_or_install_failure(self):
        self.updater._downloaded(self.release, None, True)
        self.install.installAddon.side_effect = RuntimeError("test install failure")
        self.updater._downloaded(self.release, b"verified package", False)
        self.assertEqual(self.events, [])
        self.beep.assert_not_called()
        self.assertFalse(self.updater._pending_restart)
        self.assertEqual(self.updater._error.call_count, 2)

    def test_warning_failure_still_shows_restart_prompt(self):
        self.beep.side_effect = RuntimeError("test sound failure")
        self.updater._downloaded(self.release, b"verified package", False)
        self.assertEqual(self.events, ["installed", "prompt"])
        self.assertTrue(self.updater._pending_restart)
        self.log.debugWarning.assert_called_once()


if __name__ == "__main__":
    unittest.main()
