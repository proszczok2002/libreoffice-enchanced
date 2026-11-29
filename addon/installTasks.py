"""Remember upgrades until NVDA starts the installed package."""

from pathlib import Path

import addonHandler
from logHandler import log


def onInstall():
    try:
        current = addonHandler.getCodeAddon()
        for previous in addonHandler.getAvailableAddons():
            if previous.name != current.name or previous.path == current.path or previous.isPendingInstall:
                continue
            previous_version = tuple(map(int, previous.version.split(".")))
            current_version = tuple(map(int, current.version.split(".")))
            if previous_version < current_version:
                Path(current.path, "updated-from").write_text(previous.version, encoding="utf-8")
            break
    except (OSError, ValueError):
        log.debugWarning("Could not mark the LibreOffice add-on update", exc_info=True)
