"""Verify preview activation and compatibility without opening a host dialog."""

import ast
from html import escape
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock, patch

from test_office_worker import SOURCE_DIRECTORY


class PreviewDialogTests(unittest.TestCase):
    def setUp(self):
        path = SOURCE_DIRECTORY / "preview.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        (Path(temp.name) / "message.html").write_text(
            "<title>{{TITLE}}</title><main>{{MESSAGE}}</main>", encoding="utf-8"
        )
        self.frame = Mock()
        self.frame.GetHandle.return_value = 11
        self.ui = SimpleNamespace(browseableMessage=Mock(), isRunningOnSecureDesktop=Mock(return_value=False))
        self.dialog = MagicMock()
        self.dialog.__enter__.return_value = self.dialog
        self.dialog_type = Mock(return_value=self.dialog)
        self.dialog.IsShown.return_value = True
        self.dialog.GetHandle.return_value = 22
        self.webview = Mock()
        self.dialog.GetChildren.return_value = [Mock(), self.webview]
        self.clean = Mock(return_value='<h2 id="page-1">Page</h2>')
        self.addCleanup(patch.stopall)
        patch.dict(sys.modules, {
            "nh3": SimpleNamespace(clean=self.clean),
            "wx.html2": SimpleNamespace(WebView=type(self.webview)),
        }).start()
        self.native = SimpleNamespace(HtmlMessageDialog=self.dialog_type)
        self.wx = SimpleNamespace(EVT_ACTIVATE=object(), CallAfter=Mock())
        self.win_user = SimpleNamespace(getForegroundWindow=Mock(return_value=22), setForegroundWindow=Mock())
        namespace = {
            "Path": Path, "escape": escape, "globalVars": SimpleNamespace(appDir=temp.name),
            "gui": SimpleNamespace(mainFrame=self.frame), "nvda_message": self.native,
            "ui": self.ui, "wx": self.wx, "winUser": self.win_user, "log": Mock(),
        }
        exec(compile(tree, str(path), "exec"), namespace)
        self.show = namespace["show_html_preview"]

    def test_modern_preview_is_modal_with_sanitized_content_and_esc(self):
        self.show('<div>Raw shape</div>', '<Drawing>')
        self.clean.assert_called_once_with('<div>Raw shape</div>', attributes={"a": {"href"}, "h2": {"id"}})
        self.dialog_type.assert_called_once_with(
            self.frame, '<title>&lt;Drawing&gt;</title><main><h2 id="page-1">Page</h2></main>',
            '<Drawing>', buttons=None,
        )
        self.dialog.addCloseButton.assert_called_once_with(fallbackAction=True)
        self.dialog.ShowModal.assert_called_once_with()
        self.dialog.__exit__.assert_called_once()
        self.frame.prePopup.assert_called_once_with()
        self.frame.postPopup.assert_called_once_with()
        self.ui.browseableMessage.assert_not_called()

    def test_activation_focuses_content_only_when_the_dialog_is_active(self):
        self.show("Shape", "Drawing")
        activate = self.dialog.Bind.call_args[0][1]
        self.wx.CallAfter.reset_mock()
        event = Mock()
        event.GetActive.return_value = False
        activate(event)
        self.wx.CallAfter.assert_not_called()
        event.GetActive.return_value = True
        activate(event)
        focus = self.wx.CallAfter.call_args[0][0]
        self.win_user.getForegroundWindow.return_value = 33
        focus()
        self.webview.SetFocus.assert_not_called()
        self.win_user.getForegroundWindow.return_value = 22
        focus()
        focus()
        self.webview.SetFocus.assert_called_once_with()
        self.dialog.Unbind.assert_called_once_with(self.wx.EVT_ACTIVATE, handler=activate)

    def test_initial_activation_recovers_the_preview_instead_of_the_hidden_nvda_frame(self):
        self.win_user.getForegroundWindow.side_effect = [11, 11, 22]
        self.dialog.ShowModal.side_effect = lambda: self.wx.CallAfter.call_args[0][0]()
        self.show("Shape", "Drawing")
        self.dialog.Raise.assert_called_once_with()
        self.win_user.setForegroundWindow.assert_called_once_with(22)
        self.webview.SetFocus.assert_called_once_with()

    def test_initial_activation_leaves_other_foreground_windows_alone(self):
        self.win_user.getForegroundWindow.return_value = 33
        self.dialog.ShowModal.side_effect = lambda: self.wx.CallAfter.call_args[0][0]()
        self.show("Shape", "Drawing")
        self.dialog.Raise.assert_not_called()
        self.win_user.setForegroundWindow.assert_not_called()
        self.webview.SetFocus.assert_not_called()

    def test_initial_activation_checks_the_foreground_again_after_raising(self):
        self.win_user.getForegroundWindow.side_effect = [11, 33, 33]
        self.dialog.ShowModal.side_effect = lambda: self.wx.CallAfter.call_args[0][0]()
        self.show("Shape", "Drawing")
        self.dialog.Raise.assert_called_once_with()
        self.win_user.setForegroundWindow.assert_not_called()
        self.webview.SetFocus.assert_not_called()

    def test_legacy_and_secure_nvda_keep_the_builtin_path(self):
        native = self.native.HtmlMessageDialog
        del self.native.HtmlMessageDialog
        self.show("Shape", "Drawing")
        self.native.HtmlMessageDialog = native
        self.ui.isRunningOnSecureDesktop.return_value = True
        self.show("Slide", "Presentation")
        self.assertEqual(self.ui.browseableMessage.call_count, 2)
        self.ui.browseableMessage.assert_any_call("Shape", title="Drawing", isHtml=True)
        self.ui.browseableMessage.assert_any_call("Slide", title="Presentation", isHtml=True)
        self.dialog_type.assert_not_called()

    def test_modal_error_still_releases_the_popup(self):
        self.dialog.ShowModal.side_effect = RuntimeError("display failed")
        with self.assertRaisesRegex(RuntimeError, "display failed"):
            self.show("Shape", "Drawing")
        self.frame.postPopup.assert_called_once_with()
        self.dialog.__exit__.assert_called_once()


class PreviewOriginTests(unittest.TestCase):
    def test_leaving_the_document_before_popup_does_not_open_it(self):
        path = SOURCE_DIRECTORY / "__init__.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        app = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "AppModule")
        tree.body = [node for node in app.body if getattr(node, "name", None) == "_show_preview"]
        deferred = Mock()
        show = Mock()
        app = SimpleNamespace(_view=object(), window=32)
        focus = SimpleNamespace(appModule=app, windowHandle=32)
        namespace = {
            "api": SimpleNamespace(getFocusObject=lambda: focus),
            "wx": SimpleNamespace(CallAfter=deferred), "show_html_preview": show,
        }
        exec(compile(tree, str(path), "exec"), namespace)
        namespace["_show_preview"](app, ("Drawing", "Shape"))
        focus.windowHandle = 99
        deferred.call_args[0][0]()
        show.assert_not_called()
        focus.windowHandle = 32
        app._view = object()
        deferred.call_args[0][0]()
        show.assert_not_called()
        namespace["_show_preview"](app, ("Drawing", "Shape"))
        deferred.call_args[0][0]()
        show.assert_called_once_with("Shape", "Drawing")

    def test_math_browse_opens_a_safe_preview_preserving_formula_layout(self):
        path = SOURCE_DIRECTORY / "__init__.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        app = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "AppModule")
        command = next(node for node in app.body if getattr(node, "name", None) == "script_officeBrowse")
        command.decorator_list = []
        tree.body = [command]
        preview = Mock()
        document = SimpleNamespace(model=object())
        namespace = {
            "escape": escape, "_": lambda value: value,
            "property_value": lambda *args: "x < y & z\nnewline",
        }
        exec(compile(tree, str(path), "exec"), namespace)
        module = SimpleNamespace(
            writer_root=None, kind="math", window=52, _show_preview=preview,
            _current_document=Mock(return_value=document),
            _submit_view=lambda action, report: report(action("office")),
        )
        namespace["script_officeBrowse"](module, None)
        module._current_document.assert_called_once_with("office", "math")
        preview.assert_called_once_with(("Formula", "<pre>x &lt; y &amp; z\nnewline</pre>"))
