"""Accessibility preferences and the NVDA add-on upgrade marker."""

import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch


ADDON = Path(__file__).resolve().parents[1] / "addon"


def load(name, path, modules):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {**modules, name: module}):
        spec.loader.exec_module(module)
    return module


class AccessOptionsTests(unittest.TestCase):
    def setUp(self):
        name = "testAccessOptionsPackage"
        package = ModuleType(name)
        package.__path__ = []
        localization = ModuleType(name + ".localization")
        localization.translate = lambda message: message
        self.settings = load(
            name + ".accessOptions", ADDON / "appModules/libreofficeEnchanced/accessOptions.py",
            {name: package, localization.__name__: localization, "logHandler": SimpleNamespace(log=Mock())},
        )

    def test_all_features_enabled_without_preferences(self):
        with TemporaryDirectory() as directory:
            path = self.settings.initialize_access_options(directory)
            self.assertTrue(self.settings.show_update_news())
            for key in self.settings.SETTING_KEYS:
                self.assertTrue(self.settings.allowed(key))
            self.assertFalse(path.exists())

    def test_module_and_feature_preferences_survive_restart(self):
        with TemporaryDirectory() as directory:
            path = self.settings.initialize_access_options(directory)
            self.settings.AccessOptions(frozenset({"draw", "calcNotes"})).save(path)
            self.assertTrue(self.settings.allowed("calc", "calcNotes"))
            self.settings.initialize_access_options(directory)
            self.assertFalse(self.settings.allowed("calc", "calcNotes"))
            self.assertTrue(self.settings.allowed("calc", "calcElements"))
            self.assertFalse(self.settings.allowed("draw", "drawElements"))
            self.assertTrue(self.settings.allowed("writer", "writerReading"))

    def test_global_disable_keeps_automatic_notes_independent(self):
        with TemporaryDirectory() as directory:
            path = self.settings.initialize_access_options(directory)
            path.write_text('{"disabled": ["enabled"]}', encoding="utf-8")
            self.settings.initialize_access_options(directory)
            self.assertFalse(self.settings.allowed())
            self.assertFalse(self.settings.allowed("writer", "writerReading"))
            self.assertTrue(self.settings.show_update_news())

    def test_unrecognized_or_corrupt_options_use_defaults(self):
        with TemporaryDirectory() as directory:
            path = self.settings.initialize_access_options(directory)
            for contents in ('[]', 'missing:', json.dumps({"disabled": [["writer"], "unknown", False]})):
                with self.subTest(contents=contents):
                    path.write_text(contents, encoding="utf-8")
                    self.settings.initialize_access_options(directory)
                    self.assertTrue(self.settings.allowed("writer", "writerReading"))


class UpgradeNotesTests(unittest.TestCase):
    def marker(self, old_version=None, old_pending=False):
        with TemporaryDirectory() as directory:
            new = SimpleNamespace(name="LibreOffice", path=directory, version="1.1.0", isPendingInstall=True)
            addons = [new]
            if old_version is not None:
                addons.append(SimpleNamespace(name=new.name, path="previous", version=old_version, isPendingInstall=old_pending))
            handler = SimpleNamespace(getCodeAddon=lambda: new, getAvailableAddons=lambda: iter(addons))
            module = load(
                "testUpgradeInstallTasks", ADDON / "installTasks.py",
                {"addonHandler": handler, "logHandler": SimpleNamespace(log=Mock())},
            )
            module.onInstall()
            marker = Path(directory, "updated-from")
            return marker.read_text(encoding="utf-8") if marker.exists() else None

    def test_an_upgrade_creates_marker(self):
        self.assertEqual(self.marker("1.0.2"), "1.0.2")

    def test_other_package_installs_do_not_create_marker(self):
        for version, pending in ((None, False), ("1.1.0", False), ("1.2.0", False), ("1.0.2", True)):
            with self.subTest(version=version, pending=pending):
                self.assertIsNone(self.marker(version, pending))


if __name__ == "__main__":
    unittest.main()
