"""Verify the language policy and translations in the built package."""

import ast
import ctypes
import json
import sys
from pathlib import Path
from string import Formatter
from tempfile import TemporaryDirectory
from types import ModuleType
from unittest.mock import patch
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
LOCALIZATION = "appModules/libreofficeEnchanced/localization.py"
POLISH_CATALOG = "locale/pl/LC_MESSAGES/nvda.mo"


def windows_ui_language():
    kernel32 = ctypes.windll.kernel32
    kernel32.GetUserDefaultUILanguage.restype = ctypes.c_ushort
    name = ctypes.create_unicode_buffer(85)
    if kernel32.LCIDToLocaleName(kernel32.GetUserDefaultUILanguage(), name, len(name), 0):
        return name.value
    return "en"


def check_selection(code, module_path, text, windows_language, expected):
    handler = ModuleType("languageHandler")
    handler.getWindowsLanguage = lambda: windows_language
    # A manually selected NVDA language must not affect the add-on.
    handler.getLanguage = lambda: "de_DE" if expected == "pl" else "pl_PL"

    module = {"__file__": str(module_path)}
    with patch.dict(sys.modules, {"languageHandler": handler}):
        exec(code, module)

    assert module["language"] == expected, windows_language
    translate = module["translate"]
    for message, polish in text.items():
        assert translate(message) == (polish if expected == "pl" else message), (windows_language, message)
    print(f"Windows language {windows_language!r} -> {expected} ({len(text)} strings)")


def fields(text):
    return sorted(field for _, field, _, _ in Formatter().parse(text) if field is not None)


def main():
    pack = Path(sys.argv[1]).resolve()
    polish = json.loads((ROOT / "translations" / "pl.json").read_text(encoding="utf-8"))
    with ZipFile(pack) as archive, TemporaryDirectory(prefix="lo-addon-locale-") as installed:
        assert archive.testzip() is None
        code = compile(archive.read(LOCALIZATION), LOCALIZATION, "exec")
        archive.extract(POLISH_CATALOG, installed)
        module_path = Path(installed) / LOCALIZATION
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
        assert keys == set(polish), (keys - set(polish), set(polish) - keys)
        assert all(fields(source) == fields(translated) for source, translated in polish.items())
        for locale, result in {
            "pl_PL": "pl", "pl-PL": "pl", "PL": "pl",
            "en_US": "en", "en-GB": "en", "de-DE": "en",
            "fr_FR": "en", "ja-JP": "en", "cs_CZ": "en", "": "en",
        }.items():
            check_selection(code, module_path, polish, locale, result)
        actual = windows_ui_language()
        actual_result = "pl" if actual.split("-")[0].lower() == "pl" else "en"
        print("Host Windows UI:")
        check_selection(code, module_path, polish, actual, actual_result)


if __name__ == "__main__":
    main()

