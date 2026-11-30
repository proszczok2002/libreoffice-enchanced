"""Check NVDA updater dialogs and installers without starting NVDA."""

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
        self.legacy_install = ModuleType("_addonStore.install")
        self.legacy_install.installAddon = Mock(side_effect=lambda path: self.events.append("legacy install"))
        legacy_store = ModuleType("_addonStore")
        legacy_store.__path__ = []
        loaded = patch.dict(sys.modules, {
            "addonStore": store,
            "addonStore.install": self.install,
            "_addonStore": legacy_store,
            "_addonStore.install": self.legacy_install,
        })
        loaded.start()
        self.addCleanup(loaded.stop)
        definitions = ast.parse(SOURCE.read_text(encoding="utf-8"))
        names = {"Updater", "show_message", "_play_update_sound"}
        definitions.body = [node for node in definitions.body if getattr(node, "name", "") in names]
        self.wx = SimpleNamespace(
            STAY_ON_TOP=1, YES=2, NO=4, YES_NO=8, NO_DEFAULT=16,
            OK=32, ICON_NONE=64, ICON_ERROR=128, CallAfter=Mock(),
        )
        self.legacy_dialog = Mock(side_effect=lambda *args: self.events.append("prompt") or self.wx.NO)
        self.nvda_message = SimpleNamespace(
            DialogType=SimpleNamespace(STANDARD="standard", ERROR="error"),
            DefaultButton=SimpleNamespace(
                OK=SimpleNamespace(value="ok"),
                NO=SimpleNamespace(value="no"),
                YES=SimpleNamespace(value="yes"),
            ),
            ReturnCode=SimpleNamespace(YES="yes", NO="no"),
            MessageDialog=self.constructor,
            messageBox=self.legacy_dialog,
        )
        self.bundle_manifest = {"name": "libreoffice enchanced", "version": self.release.version}
        namespace = {
            "_": lambda text: text,
            "gui": SimpleNamespace(mainFrame=Mock()),
            "nvda_message": self.nvda_message,
            "winsound": SimpleNamespace(MessageBeep=self.beep, MB_ICONEXCLAMATION=48, MB_ICONASTERISK=64),
            "ui": SimpleNamespace(message=lambda text: self.events.append(text)),
            "wx": self.wx,
            "log": self.log,
            "TemporaryDirectory": TemporaryDirectory,
            "Path": Path,
            "core": SimpleNamespace(restart=Mock()),
            "addonHandler": SimpleNamespace(AddonBundle=lambda _: SimpleNamespace(manifest=self.bundle_manifest)),
            "UpdateError": ValueError,
        }
        exec(compile(definitions, str(SOURCE), "exec"), namespace)
        self.show_message = namespace["show_message"]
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
        self.assertEqual(self.constructor.call_args[1]["buttons"], ("no", "yes"))
        self.dialog.setDefaultFocus.assert_called_once_with("no")
        self.dialog.setFallbackAction.assert_called_once_with("no")

    def test_manual_check_plays_one_sound_at_the_up_to_date_result(self):
        self.updater._busy = False
        self.updater.check(manual=True)
        self.assertEqual(self.events, [])
        self.updater._checked(None, False, True)
        self.assertEqual(self.events, [("sound", 64), "prompt"])
        self.assertEqual(self.constructor.call_args[0][1], "No updates available. You have the latest version.")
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

    def test_legacy_dialog_has_one_explicit_sound_without_native_information_icon(self):
        del self.nvda_message.MessageDialog
        self.updater._checked(None, False, True)
        self.assertEqual(self.events, [("sound", 64), "prompt"])
        self.legacy_dialog.assert_called_once_with(
            "No updates available. You have the latest version.", "Updates",
            self.wx.OK | self.wx.ICON_NONE | self.wx.STAY_ON_TOP,
        )

    def test_legacy_dialog_default_is_safe_and_downloading_requires_yes(self):
        del self.nvda_message.MessageDialog
        self.updater._checked(self.release, False, True)
        self.assertEqual(
            self.legacy_dialog.call_args[0][2],
            self.wx.YES_NO | self.wx.NO_DEFAULT | self.wx.ICON_NONE | self.wx.STAY_ON_TOP,
        )
        self.assertEqual(self.events, [("sound", 48), "prompt"])
        self.updater._run.assert_not_called()

        self.legacy_dialog.side_effect = lambda *args: self.wx.YES
        self.updater._checked(self.release, False, True)
        self.updater._run.assert_called_once()

    def test_legacy_error_dialog_uses_native_error_icon(self):
        del self.nvda_message.MessageDialog
        self.show_message("Could not install the update", "Updates", error=True)
        self.legacy_dialog.assert_called_once_with(
            "Could not install the update", "Updates", self.wx.OK | self.wx.ICON_ERROR | self.wx.STAY_ON_TOP,
        )
        self.beep.assert_not_called()

    def test_legacy_installer_stages_verified_package_before_prompting_for_restart(self):
        def install(path):
            self.assertEqual(Path(path).read_bytes(), b"verified package")
            self.events.append("legacy install")

        self.legacy_install.installAddon.side_effect = install
        with patch.dict(sys.modules, {"addonStore": None, "addonStore.install": None}):
            self.updater._downloaded(self.release, b"verified package", False)

        self.install.installAddon.assert_not_called()
        self.assertEqual(self.events, ["legacy install", ("sound", 48), "prompt"])
        self.assertTrue(self.updater._pending_restart)
        self.wx.CallAfter.assert_not_called()

    def test_legacy_installer_failure_leaves_restart_unset(self):
        self.legacy_install.installAddon.side_effect = RuntimeError("legacy installer rejected package")
        with patch.dict(sys.modules, {"addonStore": None, "addonStore.install": None}):
            self.updater._downloaded(self.release, b"verified package", False)

        self.legacy_install.installAddon.assert_called_once()
        self.assertFalse(self.updater._pending_restart)
        self.updater._error.assert_called_once()
        self.beep.assert_not_called()

    def test_latest_installer_dependency_error_does_not_trigger_legacy_installer(self):
        def import_attribute(name):
            if name == "installAddon":
                raise ModuleNotFoundError(name="unexpected_dependency")
            raise AttributeError(name)

        broken_modern_installer = ModuleType("addonStore.install")
        broken_modern_installer.__getattr__ = import_attribute
        with patch.dict(sys.modules, {"addonStore.install": broken_modern_installer}):
            self.updater._downloaded(self.release, b"verified package", False)

        self.legacy_install.installAddon.assert_not_called()
        self.assertFalse(self.updater._pending_restart)
        self.updater._error.assert_called_once()

    def test_package_manifest_mismatch_prevents_either_installer_from_running(self):
        for key in ("name", "version"):
            with self.subTest(key=key), patch.dict(self.bundle_manifest, {key: "wrong"}):
                self.updater._downloaded(self.release, b"wrong package", False)

        self.install.installAddon.assert_not_called()
        self.legacy_install.installAddon.assert_not_called()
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
