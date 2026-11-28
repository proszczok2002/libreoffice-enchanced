"""A keyboard-accessible chooser for the document elements exposed by UNO."""

from dataclasses import dataclass
from typing import Callable

import gui
import ui
import wx
from logHandler import log

from .localization import translate as _
from .office import OFFICE_ERRORS


@dataclass
class Entry:
    label: str
    move: Callable


class ElementsDialog(wx.Dialog):
    def __init__(self, title, providers):
        super().__init__(gui.mainFrame, title=title)
        self.providers = list(providers.items())
        self.entries = []
        self.filtered = []
        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)
        self.types = wx.RadioBox(panel, label=_("Type"), choices=list(providers), majorDimension=2)
        layout.Add(self.types, 0, wx.EXPAND | wx.ALL, 8)
        filter_label = wx.StaticText(panel, label=_("Filter &by"))
        layout.Add(filter_label, 0, wx.LEFT, 8)
        self.filter = wx.TextCtrl(panel)
        layout.Add(self.filter, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        list_label = wx.StaticText(panel, label=_("&Elements"))
        layout.Add(list_label, 0, wx.LEFT | wx.TOP, 8)
        self.items = wx.ListBox(panel, size=(520, 230))
        layout.Add(self.items, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        self.status = wx.StaticText(panel, label="")
        layout.Add(self.status, 0, wx.ALL, 8)
        buttons = wx.StdDialogButtonSizer()
        self.ok = wx.Button(panel, wx.ID_OK, _("&Move to"))
        self.ok.SetDefault()
        buttons.AddButton(self.ok)
        buttons.AddButton(wx.Button(panel, wx.ID_CANCEL, _("Cancel")))
        buttons.Realize()
        layout.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        panel.SetSizer(layout)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.SetSizerAndFit(outer)
        self.SetMinSize(self.GetSize())
        self.types.Bind(wx.EVT_RADIOBOX, self._select_type)
        self.filter.Bind(wx.EVT_TEXT, self._apply_filter)
        self.items.Bind(wx.EVT_LISTBOX_DCLICK, lambda event: self.EndModal(wx.ID_OK))
        self._select_type()
        self.items.SetFocus()

    def _select_type(self, event=None):
        try:
            self.entries = list(self.providers[self.types.GetSelection()][1]())
        except OFFICE_ERRORS:
            log.debugWarning("Could not enumerate LibreOffice elements", exc_info=True)
            self.entries = []
        self._apply_filter()

    def _apply_filter(self, event=None):
        query = self.filter.GetValue().casefold().strip()
        self.filtered = [entry for entry in self.entries if query in entry.label.casefold()]
        self.items.Set([entry.label for entry in self.filtered])
        self.ok.Enable(bool(self.filtered))
        self.status.SetLabel("" if self.filtered else _("No matching elements."))
        if self.filtered:
            self.items.SetSelection(0)

    def get_entry(self):
        selection = self.items.GetSelection()
        return self.filtered[selection] if selection != wx.NOT_FOUND else None


def show_elements(title, providers):
    wx.CallAfter(_show_elements, title, providers)


def _show_elements(title, providers):
    gui.mainFrame.prePopup()
    dialog = None
    entry = None
    try:
        dialog = ElementsDialog(title, providers)
        if dialog.ShowModal() == wx.ID_OK:
            entry = dialog.get_entry()
    finally:
        if dialog:
            dialog.Destroy()
        gui.mainFrame.postPopup()
    if entry:
        try:
            entry.move()
        except OFFICE_ERRORS:
            log.debugWarning("Could not move to the LibreOffice element", exc_info=True)
            ui.message(_("Could not move to this element."))

