"""Open the bundled release notes when an installed update starts."""

from pathlib import Path

from logHandler import log
import ui

from appModules.libreofficeEnchanced.accessOptions import show_update_news
from appModules.libreofficeEnchanced.localization import language, translate as _


class ReleaseNotes:
    def __init__(self, addon):
        self.root = Path(addon.path)
        self.version = addon.manifest["version"]

    def show(self):
        try:
            document = (self.root / "doc" / language / "whats-new.html").read_text(encoding="utf-8")
        except OSError:
            log.exception("Could not read the LibreOffice add-on release notes")
            ui.message(_("Could not open the notes for this version."))
            return False
        ui.browseableMessage(
            document, title=_("What is new in libreoffice enchanced {version}").format(version=self.version),
            isHtml=True,
        )
        return True

    def show_after_update(self):
        marker = self.root / "updated-from"
        try:
            if marker.is_file() and (not show_update_news() or self.show()):
                marker.unlink()
        except OSError:
            log.debugWarning("Could not clear the LibreOffice add-on update marker", exc_info=True)
