"""Verify the language policy and localized upgrade experience in the built package."""

import ast
from collections import Counter
import ctypes
from functools import partial
import json
import re
import sys
from pathlib import Path
from string import Formatter
from tempfile import TemporaryDirectory
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock, Mock, patch
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("en", "pl", "de", "hr", "fr", "ru", "es")
LOCALIZATION = "appModules/libreofficeEnchanced/localization.py"
PLUGIN = "globalPlugins/libreofficeEnchanced"
WINDOWS_LANGUAGES = ("en-US", "pl-PL", "de-DE", "hr-HR", "fr-FR", "ru-RU", "es-ES")


def windows_ui_language():
    kernel32 = ctypes.windll.kernel32
    kernel32.GetUserDefaultUILanguage.restype = ctypes.c_ushort
    name = ctypes.create_unicode_buffer(85)
    if kernel32.LCIDToLocaleName(kernel32.GetUserDefaultUILanguage(), name, len(name), 0):
        return name.value
    return "en"


def check_selection(code, module_path, messages, windows_language, expected):
    handler = ModuleType("languageHandler")
    handler.getWindowsLanguage = lambda: windows_language
    # Use the NVDA language setting only as a conflicting test value.
    handler.getLanguage = lambda: "de_DE" if expected == "pl" else "pl_PL"

    module = {"__file__": str(module_path)}
    with patch.dict(sys.modules, {"languageHandler": handler}):
        exec(code, module)

    assert module["language"] == expected, windows_language
    assert module["SUPPORTED_LANGUAGES"] == set(LANGUAGES)
    translate = module["translate"]
    for message, translation in messages.items():
        assert translate(message) == translation, (windows_language, message)
    print(f"Windows display language {windows_language!r} -> {expected} ({len(messages)} strings)")
    return translate


def fields(text):
    return Counter((name, spec, conversion) for _, name, spec, conversion in Formatter().parse(text) if name is not None)


def message_keys(archive):
    keys = set()
    for name in archive.namelist():
        if not name.startswith(("appModules/", "globalPlugins/")) or not name.endswith(".py"):
            continue
        for node in ast.walk(ast.parse(archive.read(name), filename=name)):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if any(isinstance(binding, ast.Name) and binding.id == "_" and isinstance(binding.ctx, ast.Store)
                           for binding in ast.walk(target)):
                        raise AssertionError(f"{name}:{node.lineno} shadows the translation function")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_":
                assert node.args and isinstance(node.args[0], ast.Constant), (name, node.lineno)
                keys.add(node.args[0].value)
    return keys


def check_catalog(archive, installed, locale, keys):
    messages = json.loads((ROOT / "translations" / f"{locale}.json").read_text(encoding="utf-8"))
    assert keys == set(messages), (locale, keys - set(messages), set(messages) - keys)
    for source, target in messages.items():
        assert isinstance(target, str) and target.strip() and "\ufffd" not in target, (locale, source)
        assert fields(source) == fields(target), (locale, source, target)
        assert source.count("\n") == target.count("\n"), (locale, source)
        assert source.count("&") == target.count("&"), (locale, source)
    localized_manifest = archive.read(f"locale/{locale}/manifest.ini").decode("utf-8")
    assert re.search(r'^description\s*=\s*"[^"\r\n]+"', localized_manifest, re.MULTILINE), locale
    archive.extract(f"locale/{locale}/LC_MESSAGES/nvda.mo", installed)
    return messages


def load_class(archive, name, class_name, namespace):
    tree = ast.parse(archive.read(name), filename=name)
    definition = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name)
    exec(compile(ast.Module(body=[definition], type_ignores=[]), name, "exec"), namespace)
    return namespace[class_name]


def check_after_upgrade(archive, installed, locale, translate, version, previous_version):
    install_dir = Path(installed)
    addon = SimpleNamespace(name="libreoffice enchanced", path=install_dir, version=version, manifest={"version": version})
    previous = SimpleNamespace(name=addon.name, path=install_dir / "previous", version=previous_version, isPendingInstall=False)
    log = Mock()
    handler = SimpleNamespace(getCodeAddon=lambda: addon, getAvailableAddons=lambda: (previous,))
    install = {}
    with patch.dict(sys.modules, {"addonHandler": handler, "logHandler": SimpleNamespace(log=log)}):
        exec(compile(archive.read("installTasks.py"), "installTasks.py", "exec"), install)
        install["onInstall"]()
    marker = install_dir / "updated-from"
    assert marker.read_text(encoding="utf-8") == previous.version

    root_menu, updates, dependencies, support = (Mock(), Mock(), Mock(), Mock())
    frame = Mock()
    dialog = MagicMock()
    dialog.__enter__.return_value = dialog
    wx = SimpleNamespace(
        Menu=Mock(side_effect=(root_menu, updates, dependencies, support)), Dialog=Mock(return_value=dialog),
        StaticText=Mock(), TextCtrl=Mock(), Button=Mock(), BoxSizer=Mock(), Size=Mock(),
        ID_ANY=-1, ID_CANCEL=-2, EVT_MENU=0, EVT_BUTTON=1, DEFAULT_DIALOG_STYLE=1, RESIZE_BORDER=2,
        TE_MULTILINE=4, TE_READONLY=8, VERTICAL=0, HORIZONTAL=1, EXPAND=1, LEFT=2,
    )
    namespace = {
        "Path": Path, "language": locale, "_": translate, "gui": SimpleNamespace(mainFrame=frame), "wx": wx,
        "partial": partial, "show_accessibility_settings": Mock(), "PrerequisiteDialog": Mock(), "REPOSITORY_URL": "",
        "PAYPAL_URL": "", "REVOLUT_URL": "", "AUTHOR_URL": "",
        "BoxSizerHelper": Mock(), "show_update_news": lambda: True, "ui": Mock(), "log": log,
    }
    notes_type = load_class(archive, f"{PLUGIN}/releaseNotes.py", "ReleaseNotes", namespace)
    menu_type = load_class(archive, f"{PLUGIN}/menu.py", "ToolsMenu", namespace)
    notes = notes_type(addon)
    menu = menu_type(addon, Mock(), install_dir / "settings.json", notes)
    updates.Append.assert_any_call(wx.ID_ANY, translate("Check now…"))
    root_menu.AppendSubMenu.assert_any_call(updates, translate("Updates"))
    root_menu.Append.assert_any_call(wx.ID_ANY, translate("Accessibility settings…"))
    assert menu._help == install_dir / "doc" / locale / "readme.html"
    assert menu._help.is_file()
    notes.show_after_update()
    assert not marker.exists(), locale
    assert wx.Dialog.call_args[1]["title"] == translate("What is new in libreoffice enchanced {version}").format(version=version)
    text_control = wx.TextCtrl.call_args[1]
    assert text_control["name"] == translate("Release notes") and text_control["style"] & wx.TE_READONLY
    assert text_control["value"] == (install_dir / "doc" / locale / "whats-new.txt").read_text(encoding="utf-8").strip()
    wx.Button.assert_any_call(dialog, label=translate("Copy to clipboard"))
    dialog.ShowModal.assert_called_once_with()
    assert not log.exception.called
    print(f"Upgrade {previous.version} -> {version} ({locale}): menu, guide and read-only release notes")


def main():
    pack = Path(sys.argv[1]).resolve()
    previous_version = sys.argv[2] if len(sys.argv) > 2 else "1.1.11"
    with ZipFile(pack) as archive, TemporaryDirectory(prefix="lo-addon-locale-") as installed:
        assert archive.testzip() is None
        version = re.search(r'^version = "([0-9.]+)"\r?$', archive.read("manifest.ini").decode("utf-8"), re.MULTILINE)[1]
        code = compile(archive.read(LOCALIZATION), LOCALIZATION, "exec")
        module_path = Path(installed) / LOCALIZATION
        keys = message_keys(archive)
        messages = {"en": {key: key for key in keys}}
        for locale in LANGUAGES:
            if locale != "en":
                messages[locale] = check_catalog(archive, installed, locale, keys)
            for doc in ("readme.html", "whats-new.txt"):
                member = f"doc/{locale}/{doc}"
                text = archive.read(member).decode("utf-8")
                assert text.strip() and "\ufffd" not in text, member
                if doc == "readme.html":
                    assert re.search(r'<html\s+lang=["\x27]' + locale + r'["\x27]', text, re.IGNORECASE), member
                else:
                    assert version in text, member
                archive.extract(member, installed)

        for windows_locale, expected in zip(WINDOWS_LANGUAGES, LANGUAGES):
            translate = check_selection(code, module_path, messages[expected], windows_locale, expected)
            check_after_upgrade(archive, installed, expected, translate, version, previous_version)
        variants = {
            "DE_at": "de", "HR": "hr", "fr_CA": "fr", "ES-mx": "es", "ru_UA": "ru",
            "PL": "pl", "en_GB": "en", "it-IT": "en", "sr-Latn-RS": "en", "ja-JP": "en", None: "en", "": "en",
        }
        for windows_locale, expected in variants.items():
            translate = check_selection(code, module_path, messages[expected], windows_locale, expected)
            if windows_locale == "it-IT":
                check_after_upgrade(archive, installed, expected, translate, version, previous_version)
        if sys.platform == "win32":
            actual = windows_ui_language()
            primary = actual.replace("_", "-").split("-", 1)[0].lower()
            expected = primary if primary in LANGUAGES else "en"
            print("Host Windows UI:")
            check_selection(code, module_path, messages[expected], actual, expected)


if __name__ == "__main__":
    main()
