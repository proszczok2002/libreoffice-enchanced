"""Choose document elements while UNO data is prepared on the worker."""

from dataclasses import dataclass
from typing import Callable

import gui
import wx

from .localization import translate as _


@dataclass
class Entry:
    label: str
    move: Callable


class ElementsDialog(wx.Dialog):
    def __init__(self, title, categories, load):
        super().__init__(gui.mainFrame, title=title)
        self.load = load
        self.request = None
        self.entries = []
        self.filtered = []
        self.loading = False
        self.failed = False
        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)
        self.types = wx.RadioBox(panel, label=_("Type"), choices=list(categories), majorDimension=2)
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
        request = self.request = object()
        self.entries = []
        self.loading = True
        self.failed = False
        self._apply_filter()
        self.load(self.types.GetSelection(), lambda: self.request is request, self._loaded)

    def _loaded(self, entries):
        self.entries = entries or []
        self.loading = False
        self.failed = entries is None
        self._apply_filter()

    def _apply_filter(self, event=None):
        query = self.filter.GetValue().casefold().strip()
        self.filtered = [index for index, label in enumerate(self.entries) if query in label.casefold()]
        self.items.Set([self.entries[index] for index in self.filtered])
        self.ok.Enable(bool(self.filtered))
        if self.loading:
            self.status.SetLabel(_("Loading elements…"))
        elif self.failed:
            self.status.SetLabel(_("Could not read this LibreOffice view."))
        else:
            self.status.SetLabel("" if self.filtered else _("No matching elements."))
        if self.filtered:
            self.items.SetSelection(0)

    def selection(self):
        selection = self.items.GetSelection()
        if selection != wx.NOT_FOUND:
            return self.types.GetSelection(), self.filtered[selection]


def show_elements(title, categories, load, finish):
    frame = gui.mainFrame
    frame.prePopup()
    selection = None
    try:
        with ElementsDialog(title, categories, load) as dialog:
            try:
                if dialog.ShowModal() == wx.ID_OK:
                    selection = dialog.selection()
            finally:
                dialog.request = None
    finally:
        frame.postPopup()
        finish(selection)
