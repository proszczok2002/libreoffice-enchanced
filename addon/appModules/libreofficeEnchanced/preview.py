"""Display a structured document preview with initial focus on its content."""

from html import escape
from pathlib import Path

import globalVars
import gui
from gui import message as nvda_message
import ui
import winUser
import wx
from logHandler import log


def show_html_preview(text, title):
    dialog_type = getattr(nvda_message, "HtmlMessageDialog", None)
    is_secure = getattr(ui, "isRunningOnSecureDesktop", None)
    if dialog_type is None or (is_secure and is_secure()):
        ui.browseableMessage(text, title=title, isHtml=True)
        return

    frame = gui.mainFrame
    try:
        from nh3 import clean
        from wx.html2 import WebView

        template = (Path(globalVars.appDir) / "message.html").read_text(encoding="utf-8")
        # Retain the targets of the preview's internal page and slide links.
        body = clean(text, attributes={"a": {"href"}, "h2": {"id"}})
        document = template.replace("{{TITLE}}", escape(title)).replace("{{MESSAGE}}", body)
        dialog = dialog_type(frame, document, title, buttons=None)
    except (ImportError, OSError, RuntimeError):
        log.debugWarning("Could not create a LibreOffice preview dialog", exc_info=True)
        ui.browseableMessage(text, title=title, isHtml=True)
        return

    with dialog:
        dialog.addCloseButton(fallbackAction=True)
        content = next((child for child in dialog.GetChildren() if isinstance(child, WebView)), None)
        if content is not None:
            focused = False

            def focus_content():
                nonlocal focused
                if (not focused and dialog and dialog.IsShown()
                        and winUser.getForegroundWindow() == dialog.GetHandle()):
                    focused = True
                    dialog.Unbind(wx.EVT_ACTIVATE, handler=on_activate)
                    content.SetFocus()

            def on_activate(event):
                event.Skip()
                if event.GetActive():
                    wx.CallAfter(focus_content)

            def activate_preview():
                if not dialog or not dialog.IsShown():
                    return
                frame_window = frame.GetHandle()
                # prePopup may leave the hidden NVDA frame in the foreground.
                if frame_window and winUser.getForegroundWindow() == frame_window:
                    dialog.Raise()
                    if winUser.getForegroundWindow() == frame_window:
                        winUser.setForegroundWindow(dialog.GetHandle())
                focus_content()

            dialog.Bind(wx.EVT_ACTIVATE, on_activate)

        frame.prePopup()
        try:
            if content is not None:
                wx.CallAfter(activate_preview)
            dialog.ShowModal()
        finally:
            frame.postPopup()
