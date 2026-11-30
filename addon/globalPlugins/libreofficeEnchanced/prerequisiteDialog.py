"""Check LibreOffice's Visual C++ runtime and offer the verified Microsoft installer."""

from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
from threading import Thread
from uuid import uuid4

import gui
from logHandler import log
import ui
import wx

from appModules.libreofficeEnchanced.accessOptions import write_json
from appModules.libreofficeEnchanced.localization import translate as _

from . import prerequisites
from .prerequisiteDownload import download_verified_installer
from .updater import show_message


class PrerequisiteDialog:
    def __init__(self, profile: Path):
        self._warning_path = profile / "libreofficeEnchanced-prerequisites.json"
        self._installers = profile / "libreofficeEnchanced-installers"
        self._warned = set()
        self._startup = None
        self._busy = self._closed = False

    def start(self):
        # Stagger this check with the update notes and do the file work off the GUI thread.
        self._startup = wx.CallLater(4000, self._check_registered, False)

    def close(self):
        self._closed = True
        self._stop_startup()

    def _stop_startup(self):
        if self._startup is not None:
            self._startup.Stop()
            self._startup = None

    def _can_check(self, manual):
        if self._closed:
            return False
        if self._busy:
            if manual:
                ui.message(_("A LibreOffice Visual C++ check or download is already in progress."))
            return False
        return True

    def check_installed(self):
        self._check_registered(True)

    def _check_registered(self, manual):
        self._stop_startup()
        if not self._can_check(manual):
            return

        def inspect():
            executable = prerequisites.registered_office()
            return prerequisites.inspect_office(executable) if executable is not None else None

        self._run(inspect, partial(self._checked, manual=manual))

    def check_portable(self):
        if not self._can_check(True):
            return
        self._stop_startup()
        frame = gui.mainFrame
        frame.prePopup()
        try:
            with wx.FileDialog(
                frame,
                message=_("Choose soffice.exe or LibreOfficePortable.exe"),
                wildcard=_("Windows executables (*.exe)|*.exe"),
                style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
            ) as dialog:
                if dialog.ShowModal() != wx.ID_OK:
                    return
                executable = Path(dialog.GetPath())
        finally:
            frame.postPopup()
        self._run(lambda: prerequisites.inspect_office(executable), partial(self._checked, manual=True))

    def _run(self, action, completed):
        if self._closed:
            return
        self._busy = True

        def worker():
            try:
                result = action()
            except prerequisites.PrerequisiteUnavailable:
                log.debugWarning("Could not establish LibreOffice Visual C++ requirements", exc_info=True)
                result, failed = None, True
            except Exception:
                log.exception("LibreOffice Visual C++ check or download failed")
                result, failed = None, True
            else:
                failed = False
            if not self._closed:
                wx.CallAfter(self._finished, completed, result, failed)

        try:
            Thread(target=worker, name="LibreOffice Visual C++ check", daemon=True).start()
        except RuntimeError:
            log.exception("Could not start the LibreOffice Visual C++ check")
            self._finished(completed, None, True)

    def _finished(self, completed, result, failed):
        self._busy = False
        if not self._closed:
            completed(result, failed)

    def _first_warning(self, result):
        identity = (
            str(result.executable).casefold(),
            result.architecture,
            sorted({file.casefold() for file in result.missing}),
        )
        fingerprint = sha256(json.dumps(identity).encode("utf-8")).hexdigest()
        try:
            saved = json.loads(self._warning_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = None
        if isinstance(saved, list):
            self._warned.update(item for item in saved if isinstance(item, str))
        if fingerprint in self._warned:
            return False
        self._warned.add(fingerprint)
        try:
            write_json(self._warning_path, sorted(self._warned))
        except OSError:
            log.debugWarning("Could not save the LibreOffice Visual C++ warning history", exc_info=True)
        return True

    def _checked(self, result, failed, *, manual):
        if self._closed:
            return
        title = _("Visual C++ for LibreOffice")
        if failed:
            if manual:
                show_message(_("Could not check the Visual C++ runtime for this copy of LibreOffice."), title, error=True)
            return
        if result is None:
            if manual:
                show_message(
                    _("No registered LibreOffice installation was found. To check a portable copy, choose its program file."),
                    title,
                )
            return
        if not result.missing:
            if manual:
                show_message(
                    _("No missing Visual C++ runtime files were detected for LibreOffice ({architecture}).")
                    .format(architecture=result.architecture),
                    title,
                )
            return
        if not manual:
            # Let release notes and other existing dialogs finish before an unsolicited prompt.
            if any(window.IsModal() for window in wx.GetTopLevelWindows() if isinstance(window, wx.Dialog)):
                self._startup = wx.CallLater(1000, self._checked, result, False, manual=False)
                return
            if not self._first_warning(result):
                return
        notice = _(
            "LibreOffice ({architecture}) is missing the following Visual C++ runtime files.\n\n{files}\n\nLibreOffice program file\n{program}"
        ).format(
            architecture=result.architecture, files="\n".join(result.missing), program=result.executable,
        )
        prompt = _("Download the signed Visual C++ installer from Microsoft and open it? Windows may ask for administrator permission.")
        if show_message(notice + "\n\n" + prompt, title, confirm=True) and not self._closed:
            ui.message(_("Downloading the signed Microsoft Visual C++ installer."))
            destination = self._installers / uuid4().hex
            self._run(partial(download_verified_installer, result.architecture, destination), self._downloaded)

    def _downloaded(self, installer, failed):
        title = _("Visual C++ for LibreOffice")
        if failed:
            show_message(_("Could not download or verify the Microsoft Visual C++ installer."), title, error=True)
            return
        try:
            # The approved installer has its own visible setup and elevation UI.
            os.startfile(str(installer), "open")
        except OSError:
            log.debugWarning("Windows could not open the verified Visual C++ installer", exc_info=True)
            show_message(
                _("Windows could not open the installer. The verified installer was saved at {path}.").format(path=installer),
                title,
                error=True,
            )

