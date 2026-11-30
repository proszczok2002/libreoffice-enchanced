"""Select the language of the add-on from the Windows display language."""

from gettext import translation
from pathlib import Path

from languageHandler import getWindowsLanguage


SUPPORTED_LANGUAGES = frozenset(("en", "pl", "de", "hr", "fr", "ru", "es"))


windows_language = getWindowsLanguage()
primary_language = (windows_language or "en").replace("-", "_").split("_", 1)[0].casefold()
language = primary_language if primary_language in SUPPORTED_LANGUAGES else "en"
locale_path = Path(__file__).resolve().parents[2] / "locale"
translate = translation("nvda", localedir=locale_path, languages=[language], fallback=True).gettext
