"""Open the bundled release notes when an installed update starts."""

from pathlib import Path

import api
import gui
from gui.guiHelper import BoxSizerHelper
from logHandler import log
import ui
import wx

from appModules.libreofficeEnchanced.accessOptions import show_update_news
from appModules.libreofficeEnchanced.localization import language, translate as _


class ReleaseNotes:
    def __init__(self, addon):
        self.root = Path(addon.path)
        self.version = addon.manifest["version"]

    def show(self):
        try:
            document = (self.root / "doc" / language / "whats-new.txt").read_text(encoding="utf-8").strip()
        except OSError:
            log.exception("Could not read the LibreOffice add-on release notes")
            ui.message(_("Could not open the notes for this version."))
            return False

        title = _("What is new in libreoffice enchanced {version}").format(version=self.version)
        frame = gui.mainFrame
        frame.prePopup()
        try:
            with wx.Dialog(frame, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER) as dialog:
                helper = BoxSizerHelper(dialog, orientation=wx.VERTICAL)
                label = _("Release notes")
                helper.addItem(wx.StaticText(dialog, label=label))
                notes = wx.TextCtrl(
                    dialog, value=document, name=label,
                    style=wx.TE_MULTILINE | wx.TE_READONLY,
                    size=dialog.FromDIP(wx.Size(560, 280)),
                )
                helper.addItem(notes, proportion=1, flag=wx.EXPAND)
                buttons = wx.BoxSizer(wx.HORIZONTAL)
                copy = wx.Button(dialog, label=_("Copy to clipboard"))
                copy.Bind(wx.EVT_BUTTON, lambda _event: self._copy(document))
                buttons.Add(copy)
                close = wx.Button(dialog, wx.ID_CANCEL, _("Close"))
                buttons.Add(close, flag=wx.LEFT, border=dialog.FromDIP(8))
                helper.addDialogDismissButtons(buttons)
                dialog.SetSizerAndFit(helper.sizer)
                dialog.SetMinSize(dialog.GetSize())
                notes.SetInsertionPoint(0)
                notes.SetFocus()
                dialog.ShowModal()
        finally:
            frame.postPopup()
        return True

    @staticmethod
    def _copy(document):
        if api.copyToClip(document):
            ui.message(_("Release notes copied to clipboard."))
        else:
            ui.message(_("Could not copy the release notes to the clipboard."))

    def show_after_update(self):
        marker = self.root / "updated-from"
        try:
            if marker.is_file() and (not show_update_news() or self.show()):
                marker.unlink()
        except OSError:
            log.debugWarning("Could not clear the LibreOffice add-on update marker", exc_info=True)
