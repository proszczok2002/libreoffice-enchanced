"""Load the accessibility choices for the current NVDA profile."""

from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import FrozenSet

from logHandler import log

from .localization import translate as _


SECTIONS = (
    ("general", _("General"), (
        ("enabled", _("Enable LibreOffice accessibility enhancements")),
        ("showNews", _("Show what is new after updating the add-on")),
        ("textEditing", _("Announce text selection and deletion")),
    )),
    ("writer", "Writer", (
        ("writerReading", _("Browse mode and continuous reading")),
        ("writerPreparation", _("Prepare the document in the background")),
        ("writerFormatting", _("Announce the result of formatting shortcuts")),
    )),
    ("calc", "Calc", (
        ("calcReading", _("Read and navigate cells in browse mode")),
        ("calcHeaders", _("Set and announce row and column headers")),
        ("calcElements", _("Open the Calc elements list")),
        ("calcNotes", _("Read cell notes")),
    )),
    ("impress", "Impress", (
        ("impressReading", _("Open the slides for reading")),
        ("impressElements", _("Open the slide and object list")),
        ("impressSlides", _("Announce slides during a presentation")),
        ("impressNotes", _("Switch between slide content and speaker notes")),
    )),
    ("draw", "Draw", (
        ("drawReading", _("Open the drawing for reading")),
        ("drawElements", _("Open the page and object list")),
    )),
    ("base", "Base", (
        ("baseReading", _("Read and navigate the data grid")),
        ("baseRow", _("Read the current row in a separate window")),
    )),
    ("math", "Math", ()),
)

SETTING_KEYS = frozenset(
    key
    for section, _, fields in SECTIONS
    for key in (section, *(name for name, _ in fields))
) - {"general"}


@dataclass(frozen=True)
class AccessOptions:
    disabled: FrozenSet[str] = frozenset()

    def checked(self, key):
        return key not in self.disabled

    def allows(self, application=None, feature=None):
        return not self.disabled.intersection(("enabled", application, feature))

    @classmethod
    def load(cls, path):
        try:
            settings = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return cls()
        except (OSError, ValueError):
            log.debugWarning("Could not read LibreOffice accessibility options", exc_info=True)
            return cls()
        disabled = settings.get("disabled") if isinstance(settings, dict) else None
        if not isinstance(disabled, list):
            return cls()
        return cls(frozenset(key for key in disabled if isinstance(key, str) and key in SETTING_KEYS))

    def save(self, path):
        write_json(path, {"disabled": sorted(self.disabled)})


def write_json(path, data):
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", dir=path.parent, prefix=path.stem + "-", suffix=".tmp", encoding="utf-8", delete=False,
        ) as file:
            temporary = Path(file.name)
            json.dump(data, file, indent=2)
            file.write("\n")
        temporary.replace(path)
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass


_active = AccessOptions()


def initialize_access_options(config_path):
    global _active
    path = Path(config_path) / "libreofficeEnchanced-accessibility.json"
    _active = AccessOptions.load(path)
    return path


def allowed(application=None, feature=None):
    return _active.allows(application, feature)


def show_update_news():
    return _active.checked("showNews")
