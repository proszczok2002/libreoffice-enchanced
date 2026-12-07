"""Exercise the global plugin startup with old and new NVDA configuration APIs."""

import ast
from contextlib import nullcontext
from pathlib import Path
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, call


SOURCE = Path(__file__).resolve().parents[1] / "addon/globalPlugins/libreofficeEnchanced/__init__.py"
MISSING = object()


class GlobalPluginStartupTests(unittest.TestCase):
    def setUp(self):
        tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
        tree.body = [
            node for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == "GlobalPlugin"
        ]
        self.plugin_code = compile(tree, str(SOURCE), "exec")

    def check_startup(self, *, is_appx=MISSING, secure, desktop):
        config = ModuleType("config")
        if is_appx is not MISSING:
            config.isAppX = is_appx

        app_modules = SimpleNamespace(
            _getAppModuleLock=nullcontext(),
            runningTable={},
            registerExecutableWithAppModule=Mock(),
            unregisterExecutable=Mock(),
        )
        gestures = Mock()
        profile = Path("profile")
        addon = object()
        get_addon = Mock(return_value=addon)
        options = Mock(return_value=profile / "settings.json")
        updater, menu, notes, timer = Mock(), Mock(), Mock(), Mock()
        make_updater = Mock(return_value=updater)
        make_menu = Mock(return_value=menu)
        make_notes = Mock(return_value=notes)
        call_later = Mock(return_value=timer)
        scope = {
            "addonHandler": SimpleNamespace(getCodeAddon=get_addon),
            "appModuleHandler": app_modules,
            "config": config,
            "globalPluginHandler": SimpleNamespace(
                GlobalPlugin=type("BasePlugin", (), {"terminate": lambda self: None}),
            ),
            "globalVars": SimpleNamespace(appArgs=SimpleNamespace(configPath=profile, secure=secure)),
            "inputCore": SimpleNamespace(decide_executeGesture=gestures),
            "wx": SimpleNamespace(CallLater=call_later),
            "initialize_access_options": options,
            "allowed": lambda *_args: True,
            "Updater": make_updater,
            "ToolsMenu": make_menu,
            "ReleaseNotes": make_notes,
        }
        exec(self.plugin_code, scope)
        plugin = scope["GlobalPlugin"]()

        options.assert_called_once_with(profile)
        self.assertEqual(app_modules.registerExecutableWithAppModule.call_args_list, [
            call("soffice", "libreofficeEnchanced"),
            call("soffice.bin", "libreofficeEnchanced"),
        ])
        gestures.register.assert_called_once_with(plugin._observe_formatting)

        if desktop:
            get_addon.assert_called_once_with()
            make_updater.assert_called_once_with(addon)
            make_notes.assert_called_once_with(addon)
            make_menu.assert_called_once_with(addon, updater, options.return_value, notes)
            updater.start.assert_called_once_with()
            call_later.assert_called_once_with(1200, notes.show_after_update)
        else:
            for component in (get_addon, make_updater, make_notes, make_menu, call_later):
                component.assert_not_called()
            self.assertIsNone(plugin._updater)
            self.assertIsNone(plugin._tools_menu)
            self.assertIsNone(plugin._news_timer)

        plugin.terminate()
        gestures.unregister.assert_called_once_with(plugin._observe_formatting)
        self.assertEqual(app_modules.unregisterExecutable.call_args_list, [
            call("soffice"), call("soffice.bin"),
        ])
        for close in (timer.Stop, updater.close, menu.close):
            if desktop:
                close.assert_called_once_with()
            else:
                close.assert_not_called()

    def test_desktop_startup_with_or_without_is_appx(self):
        for is_appx in (False, MISSING):
            with self.subTest(is_appx=is_appx):
                self.check_startup(is_appx=is_appx, secure=False, desktop=True)

    def test_appx_startup_keeps_the_updater_and_menu_disabled(self):
        self.check_startup(is_appx=True, secure=False, desktop=False)

    def test_secure_startup_keeps_the_updater_and_menu_disabled(self):
        for is_appx in (False, True, MISSING):
            with self.subTest(is_appx=is_appx):
                self.check_startup(is_appx=is_appx, secure=True, desktop=False)


if __name__ == "__main__":
    unittest.main()
