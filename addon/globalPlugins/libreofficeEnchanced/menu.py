"""Expose add-on commands in NVDA's Tools menu."""

from functools import partial
import os
from pathlib import Path
import webbrowser

import gui
from gui.guiHelper import BoxSizerHelper
from logHandler import log
import wx

from appModules.libreofficeEnchanced.localization import language, translate as _

from .accessDialog import show_accessibility_settings
from .githubRelease import REPOSITORY_URL
from .prerequisiteDialog import PrerequisiteDialog
from .updater import MAX_INTERVAL, UpdatePreferences, show_message


PAYPAL_URL = "https://paypal.me/proszczok"
REVOLUT_URL = "https://revolut.me/r_rosiejka"
AUTHOR_URL = "https://proszczok.pl/"


class ToolsMenu:
    def __init__(self, addon, updater, access_path, news):
        self._tray = gui.mainFrame.sysTrayIcon
        self._bindings = []
        self._updater = updater
        self._prerequisites = PrerequisiteDialog(access_path.parent)
        self._help = Path(addon.path) / "doc" / language / "readme.html"

        root = wx.Menu()
        self._item(root, _("Accessibility settings…"), partial(show_accessibility_settings, access_path))
        updates = wx.Menu()
        self._item(updates, _("Check now…"), partial(updater.check, manual=True))
        self._item(updates, _("Update settings…"), self._show_update_settings)
        self._item(updates, _("Show notes for the installed version"), news.show)
        self._item(updates, _("Open latest release on GitHub"), partial(self._open_url, REPOSITORY_URL + "/releases/latest"))
        root.AppendSubMenu(updates, _("Updates"))

        dependencies = wx.Menu()
        self._item(dependencies, _("Check installed LibreOffice…"), self._prerequisites.check_installed)
        self._item(dependencies, _("Check a portable LibreOffice copy…"), self._prerequisites.check_portable)
        root.AppendSubMenu(dependencies, _("Visual C++ for LibreOffice"))

        self._item(root, _("Add-on website"), partial(self._open_url, REPOSITORY_URL))
        self._item(root, _("User guide"), self._open_help)

        support = wx.Menu()
        self._item(support, "PayPal", partial(self._open_url, PAYPAL_URL))
        self._item(support, "Revolut", partial(self._open_url, REVOLUT_URL))
        self._item(support, _("Author website"), partial(self._open_url, AUTHOR_URL))
        self._item(support, _("Report an issue"), partial(self._open_url, REPOSITORY_URL + "/issues"))
        root.AppendSubMenu(support, _("Support and contact"))

        self._root_item = self._tray.toolsMenu.AppendSubMenu(root, "libreoffice enchanced")
        self._prerequisites.start()

    def _item(self, menu, label, action):
        item = menu.Append(wx.ID_ANY, label)

        def on_menu(event):
            action()

        self._tray.Bind(wx.EVT_MENU, on_menu, item)
        self._bindings.append((item, on_menu))

    def close(self):
        self._prerequisites.close()
        for item, handler in self._bindings:
            self._tray.Unbind(wx.EVT_MENU, handler=handler, source=item)
        self._tray.toolsMenu.DestroyItem(self._root_item)
        self._bindings.clear()

    def _show_update_settings(self):
        frame = gui.mainFrame
        frame.prePopup()
        try:
            with wx.Dialog(frame, title=_("Update settings")) as dialog:
                helper = BoxSizerHelper(dialog, orientation=wx.VERTICAL)
                startup = wx.CheckBox(dialog, label=_("Check for updates when NVDA starts"))
                helper.addItem(startup)
                startup.SetValue(self._updater.preferences.check_at_startup)
                interval = helper.addLabeledControl(
                    _("Check interval in minutes (0 disables periodic checks)"),
                    wx.SpinCtrl, min=0, max=MAX_INTERVAL, initial=self._updater.preferences.interval_minutes,
                )
                helper.addDialogDismissButtons(dialog.CreateSeparatedButtonSizer(wx.OK | wx.CANCEL))
                dialog.SetSizerAndFit(helper.sizer)
                startup.SetFocus()
                if dialog.ShowModal() == wx.ID_OK:
                    self._updater.set_preferences(UpdatePreferences(startup.GetValue(), interval.GetValue()))
        except OSError:
            log.exception("Could not save libreoffice enchanced update settings")
            show_message(_("Could not save the update settings."), _("Update settings"), error=True)
        finally:
            frame.postPopup()

    def _open_help(self):
        try:
            os.startfile(self._help)
        except OSError:
            self._open_error()

    def _open_url(self, url):
        try:
            if webbrowser.open(url):
                return
        except OSError:
            log.debugWarning("Could not open a libreoffice enchanced link", exc_info=True)
        self._open_error()

    def _open_error(self):
        show_message(_("Could not open the page in your browser."), "libreoffice enchanced", error=True)
