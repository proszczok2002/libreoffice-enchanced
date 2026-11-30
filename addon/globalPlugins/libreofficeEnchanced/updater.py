"""Schedule update checks and hand verified packages to NVDA's installer."""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import winsound

import addonHandler
import core
import globalVars
import gui
from gui import message as nvda_message
from logHandler import log
import ui
import wx

from appModules.libreofficeEnchanced.accessOptions import write_json
from appModules.libreofficeEnchanced.localization import translate as _

from .githubRelease import UpdateError, download_update, latest_update


STARTUP_DELAY = 10_000
MAX_INTERVAL = 10080


def _play_update_sound(sound):
    try:
        winsound.MessageBeep(sound)
    except RuntimeError:
        log.debugWarning("Could not play a Windows updater sound", exc_info=True)


def show_message(message, title, *, confirm=False, error=False, sound=None):
    """Show a message and report whether the user accepted a confirmation."""
    dialog_class = getattr(nvda_message, "MessageDialog", None)
    if dialog_class is None:
        # Prevent the legacy dialog's default information or question icon/sound.
        style = (wx.YES_NO | wx.NO_DEFAULT) if confirm else wx.OK
        style |= (wx.ICON_ERROR if error else wx.ICON_NONE) | wx.STAY_ON_TOP
        if sound is not None:
            _play_update_sound(sound)
        return nvda_message.messageBox(message, title, style) == wx.YES

    frame = gui.mainFrame
    dialog_type = nvda_message.DialogType.ERROR if error else nvda_message.DialogType.STANDARD
    default_button = nvda_message.DefaultButton
    # Windows can focus the first control on activation even after SetDefaultItem.
    buttons = (default_button.NO.value, default_button.YES.value) if confirm else (default_button.OK.value,)
    frame.prePopup()
    try:
        with dialog_class(frame, message, title, dialog_type, buttons=buttons) as dialog:
            dialog.SetWindowStyleFlag(dialog.GetWindowStyleFlag() | wx.STAY_ON_TOP)
            if confirm:
                dialog.setDefaultFocus(nvda_message.ReturnCode.NO)
                dialog.setFallbackAction(nvda_message.ReturnCode.NO)
            if sound is not None:
                _play_update_sound(sound)
            return dialog.ShowModal() == nvda_message.ReturnCode.YES
    finally:
        frame.postPopup()


@dataclass(frozen=True)
class UpdatePreferences:
    check_at_startup: bool = True
    interval_minutes: int = 60

    @classmethod
    def load(cls, path):
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return cls()
        except (OSError, ValueError):
            log.debugWarning("Could not read libreoffice enchanced update settings", exc_info=True)
            return cls()
        defaults = cls()
        if not isinstance(saved, dict):
            return defaults
        startup = saved.get("check_at_startup")
        interval = saved.get("interval_minutes")
        return cls(
            startup if type(startup) is bool else defaults.check_at_startup,
            interval if type(interval) is int and 0 <= interval <= MAX_INTERVAL else defaults.interval_minutes,
        )

    def save(self, path):
        write_json(path, asdict(self))


class Updater:
    def __init__(self, addon):
        self._name = addon.manifest["name"]
        self._version = addon.manifest["version"]
        self._settings_path = Path(globalVars.appArgs.configPath) / "libreofficeEnchanced-updates.json"
        self.preferences = UpdatePreferences.load(self._settings_path)
        self._timer = None
        self._busy = False
        self._closed = False
        self._offered = None
        self._pending_restart = False

    def start(self):
        if self.preferences.check_at_startup:
            self._timer = wx.CallLater(STARTUP_DELAY, self.check)
        else:
            self._schedule_next()

    def close(self):
        self._closed = True
        self._stop_timer()

    def set_preferences(self, preferences):
        preferences.save(self._settings_path)
        self.preferences = preferences
        self._schedule_next()

    def _stop_timer(self):
        if self._timer is not None:
            self._timer.Stop()
            self._timer = None

    def _schedule_next(self):
        self._stop_timer()
        minutes = self.preferences.interval_minutes
        if not (self._closed or self._busy or self._pending_restart) and minutes:
            self._timer = wx.CallLater(minutes * 60_000, self.check)

    def check(self, manual=False):
        if self._closed:
            return
        if self._pending_restart:
            if manual:
                _play_update_sound(winsound.MB_ICONEXCLAMATION)
                ui.message(_("Restart NVDA to finish installing the update."))
            return
        if self._busy:
            if manual:
                _play_update_sound(winsound.MB_ICONASTERISK)
                ui.message(_("An update operation is already running."))
            return
        self._stop_timer()
        self._run(lambda: latest_update(self._version), lambda update, failed: self._checked(update, failed, manual))

    def _run(self, action, completed):
        self._busy = True

        def worker():
            try:
                result = action()
            except Exception:
                log.debugWarning("libreoffice enchanced update request failed", exc_info=True)
                wx.CallAfter(self._finish, completed, None, True)
            else:
                wx.CallAfter(self._finish, completed, result, False)

        Thread(target=worker, daemon=True, name="libreoffice enchanced update").start()

    def _finish(self, completed, result, failed):
        if self._closed:
            return
        try:
            completed(result, failed)
        finally:
            # A confirmation may have started the download in this callback.
            if not self._busy:
                self._schedule_next()

    def _checked(self, update, failed, manual):
        self._busy = False
        if failed:
            if manual:
                self._error(_("Could not check for updates on GitHub."))
            return
        if update is None:
            if manual:
                show_message(
                    _("No updates available. You have the latest version."),
                    _("Updates"),
                    sound=winsound.MB_ICONASTERISK,
                )
            return
        if not manual and self._offered == update.version:
            return
        self._offered = update.version
        self._busy = True
        try:
            message = _("Version {version} is available. You have {current}.").format(
                version=update.version, current=self._version,
            )
            notes = update.notes[:1200]
            if len(update.notes) > len(notes):
                notes += "…"
            if notes:
                message += "\n\n" + notes
            message += "\n\n" + _("Download and install this update?")
            accepted = show_message(
                message, _("Updates"), confirm=True, sound=winsound.MB_ICONEXCLAMATION,
            )
        finally:
            self._busy = False
        if accepted and not self._closed:
            _play_update_sound(winsound.MB_ICONASTERISK)
            ui.message(_("Downloading version {version}.").format(version=update.version))
            self._run(lambda: download_update(update), lambda payload, failed: self._downloaded(update, payload, failed))

    def _downloaded(self, update, payload, failed):
        if failed:
            self._busy = False
            self._error(_("Could not download or verify the update package."))
            return
        try:
            try:
                from addonStore.install import installAddon
            except ModuleNotFoundError as error:
                if error.name not in {"addonStore", "addonStore.install"}:
                    raise
                # NVDA 2023.3 used the same installer under the private package name.
                from _addonStore.install import installAddon

            with TemporaryDirectory(prefix="libreoffice-enchanced-update-") as directory:
                path = Path(directory) / "update.nvda-addon"
                path.write_bytes(payload)
                bundle = addonHandler.AddonBundle(str(path))
                if bundle.manifest["name"] != self._name or bundle.manifest["version"] != update.version:
                    raise UpdateError("The package manifest does not match the add-on and release")
                # NVDA checks API compatibility and manages the pending upgrade.
                installAddon(str(path))
        except Exception:
            log.exception("libreoffice enchanced update could not be installed")
            self._error(_("Could not install the verified update. Check the NVDA log for details."))
        else:
            self._pending_restart = True
            restart = show_message(
                _("The update is installed. Restart NVDA now?"), _("Updates"),
                confirm=True, sound=winsound.MB_ICONEXCLAMATION,
            )
            if restart:
                wx.CallAfter(core.restart)
        finally:
            self._busy = False

    def _error(self, message):
        show_message(message, _("Updates"), error=True)
