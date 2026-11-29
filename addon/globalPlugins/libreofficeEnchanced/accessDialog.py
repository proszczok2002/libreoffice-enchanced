"""Expose per-application accessibility choices in an NVDA dialog."""

import core
import gui
from gui.guiHelper import BoxSizerHelper
from gui.message import DialogType, ReturnCode
from logHandler import log
import wx

from appModules.libreofficeEnchanced.accessOptions import AccessOptions, SECTIONS
from appModules.libreofficeEnchanced.localization import translate as _
from .updater import show_message


class AccessibilityDialog(wx.Dialog):
    def __init__(self, parent, options):
        super().__init__(parent, title=_("LibreOffice Accessibility Center"))
        self.checkboxes = {}
        self.parents = {}
        helper = BoxSizerHelper(self, orientation=wx.VERTICAL)
        information = wx.StaticText(self, label=_("Accessibility settings take effect after NVDA restarts."))
        helper.addItem(information)
        tabs = wx.Notebook(self)
        helper.addItem(tabs, proportion=1, flag=wx.EXPAND)
        for section, title, fields in SECTIONS:
            page = wx.Panel(tabs)
            group = BoxSizerHelper(page, orientation=wx.VERTICAL)
            if section != "general":
                self._checkbox(page, group, options, section, _("Enable {application} enhancements").format(application=title))
            for key, label in fields:
                self._checkbox(page, group, options, key, label)
                if section != "general":
                    self.parents[key] = section
            page.SetSizer(group.sizer)
            tabs.AddPage(page, title)
        self.parents["writerPreparation"] = "writerReading"
        self.parents["impressNotes"] = "impressSlides"

        reset = wx.Button(self, label=_("Restore accessibility defaults"))
        reset.Bind(wx.EVT_BUTTON, self._reset)
        helper.addItem(reset)
        helper.addDialogDismissButtons(self.CreateSeparatedButtonSizer(wx.OK | wx.CANCEL))
        self.SetSizerAndFit(helper.sizer)
        self.SetMinSize(self.GetSize())
        self._update_enabled()
        tabs.SetFocus()

    def _checkbox(self, page, group, options, key, label):
        control = wx.CheckBox(page, label=label)
        control.SetValue(options.checked(key))
        control.Bind(wx.EVT_CHECKBOX, self._update_enabled)
        group.addItem(control)
        self.checkboxes[key] = control

    def _update_enabled(self, event=None):
        for key, parent in self.parents.items():
            source = self.checkboxes[parent]
            self.checkboxes[key].Enable(source.IsEnabled() and source.GetValue())

    def _reset(self, event):
        for control in self.checkboxes.values():
            control.SetValue(True)
        self._update_enabled()

    def options(self):
        return AccessOptions(frozenset(key for key, control in self.checkboxes.items() if not control.GetValue()))


def show_accessibility_settings(path):
    previous = AccessOptions.load(path)
    frame = gui.mainFrame
    frame.prePopup()
    try:
        with AccessibilityDialog(frame, previous) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return
            updated = dialog.options()
            if updated == previous:
                return
            updated.save(path)
    except OSError:
        log.exception("Could not save LibreOffice accessibility options")
        show_message(_("Could not save the accessibility settings."), _("LibreOffice Accessibility Center"), dialog_type=DialogType.ERROR)
        return
    finally:
        frame.postPopup()

    if show_message(
        _("Accessibility settings were saved. Restart NVDA now to apply them?"),
        _("LibreOffice Accessibility Center"), confirm=True,
    ) == ReturnCode.YES:
        wx.CallAfter(core.restart)
