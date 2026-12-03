"""Exercise Ctrl+A dispatch and focus changes with Writer's app module."""

import ast
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock


SOURCE = Path(__file__).resolve().parents[1] / "addon/appModules/libreofficeEnchanced/__init__.py"
FRAME = "SALFRAME"
PARAGRAPH = object()
DOCUMENT = object()
TABLE_CELL = object()
PROTECTED = object()


class WriterEditingText:
    def __init__(self, app, window, mode=None):
        self.appModule = app
        self.windowHandle = window
        self.windowClassName = FRAME
        self.role = PARAGRAPH
        self.states = set()
        self.treeInterceptor = mode
        self.IAccessibleTextObject = SimpleNamespace(nCharacters=20)
        self.flowsFrom = self.flowsTo = None
        self.selection = ""


class WriterBrowseMode:
    def __init__(self, root, *, pass_through):
        self.rootNVDAObject = root
        self.passThrough = pass_through
        self.select_all_in_browse = Mock(side_effect=lambda: not self.passThrough)


class KeyboardGesture:
    def __init__(self, identifier, *, modifier=False):
        self.normalizedIdentifiers = (identifier,)
        self.isModifier = modifier


class NativeSofficeAppModule:
    def getScript(self, gesture):
        return self.script_officeSelectText


class WriterSelectionDispatchTests(unittest.TestCase):
    def setUp(self):
        self.window = 27
        self.root = self.document(self.window)
        self.focus = None
        self.ancestors = [self.root]
        self.call_later = Mock()
        self.window_kind = Mock(return_value="writer")
        self.spoken = Mock()
        self.message = Mock()
        source = ast.parse(SOURCE.read_text(encoding="utf-8"))
        source.body = [
            node for node in source.body
            if isinstance(node, ast.ClassDef) and node.name == "AppModule"
        ]
        namespace = {
            "SofficeAppModule": NativeSofficeAppModule,
            "allowed": lambda *_args: True,
            "api": SimpleNamespace(
                getFocusObject=lambda: self.focus,
                getFocusAncestors=lambda: self.ancestors,
            ),
            "controlTypes": SimpleNamespace(State=SimpleNamespace(PROTECTED=PROTECTED)),
            "core": SimpleNamespace(callLater=self.call_later),
            "EDIT_ERRORS": (AttributeError, RuntimeError),
            "FRAME_CLASSES": (FRAME,),
            "GRID_ROLES": (TABLE_CELL,),
            "DIRECTIONS": {},
            "SAY_ALL_OPTIONS": {},
            "CATEGORY": "LibreOffice",
            "COPY_TEXT_GESTURE": "kb:c+control",
            "WriterEditingText": WriterEditingText,
            "WriterBrowseMode": WriterBrowseMode,
            "KeyboardInputGesture": KeyboardGesture,
            "TextSelectionFeedback": WriterEditingText,
            "STRUCTURAL_SELECTION": object(),
            "selected_text": lambda focus: focus.selection,
            "speak_selection_count": self.spoken,
            "ui": SimpleNamespace(message=self.message),
            "is_writer_document": lambda obj: obj.role is DOCUMENT,
            "window_kind": self.window_kind,
            "_": lambda message: message,
            "script": lambda **_kwargs: lambda method: method,
        }
        exec(compile(source, str(SOURCE), "exec"), namespace)
        module = namespace["AppModule"]
        self.app = module.__new__(module)
        self.app.window = self.window
        self.app.kind = "writer"
        self.app.writer_root = self.root
        self.app.is_grid = self.app.in_show = False
        self.app._view = object()
        self.app._text_selection = self.app._reported_writer_selection = None
        self.app.calc = SimpleNamespace(headers=None)
        self.app._prepare_writer = Mock()
        self.app._scan_writer_selection = Mock()
        self.app.office_background = SimpleNamespace(submit=Mock())
        self.focus = WriterEditingText(
            self.app, self.window, WriterBrowseMode(self.root, pass_through=True)
        )

    @staticmethod
    def document(window):
        return SimpleNamespace(windowHandle=window, windowClassName=FRAME, role=DOCUMENT)

    def gain_focus(self, focus):
        self.focus = focus
        next_handler = Mock()
        self.app.event_gainFocus(focus, next_handler)
        next_handler.assert_called_once_with()

    def test_writer_table_cell_does_not_invalidate_ctrl_a_in_same_document(self):
        self.app.script_officeSelectText(SimpleNamespace(send=Mock()))
        request = self.app._text_selection
        view = self.app._view
        self.assertIsNotNone(request)

        self.gain_focus(SimpleNamespace(windowHandle=self.window, windowClassName=FRAME, role=TABLE_CELL))

        self.assertIs(request, self.app._text_selection)
        self.assertIs(view, self.app._view)
        self.assertFalse(self.app.is_grid)

    def test_selection_suppression_ends_after_switching_writer_documents(self):
        self.app.script_officeSelectText(SimpleNamespace(send=Mock()))
        self.assertIsNotNone(self.app._text_selection)
        self.ancestors = [self.document(self.window + 1)]

        self.gain_focus(WriterEditingText(self.app, self.window + 1))

        self.assertIsNone(self.app._text_selection)
        self.assertIs(self.app.writer_root, self.ancestors[0])

    def test_focus_mode_dispatch_uses_current_document_before_cached_metadata(self):
        self.app.kind = self.app.writer_root = self.app.window = None
        self.window_kind.return_value = None
        gesture = SimpleNamespace(send=Mock())

        command = self.app.getScript(gesture)
        self.assertEqual(command, self.app.script_officeSelectText)
        command(gesture)

        gesture.send.assert_called_once_with()
        self.assertIsNotNone(self.app._text_selection)
        self.assertTrue(any(
            callback == self.app._fetch_writer_selection
            for _, callback, *_ in (call[0] for call in self.call_later.call_args_list)
        ))

    def test_first_discovery_of_writer_does_not_cancel_its_pending_count(self):
        self.app.kind = self.app.writer_root = self.app.window = None
        self.app.script_officeSelectText(SimpleNamespace(send=Mock()))
        request, view = self.app._text_selection, self.app._view

        self.gain_focus(self.focus)

        self.assertEqual(self.app.kind, "writer")
        self.assertIs(self.app._text_selection, request)
        self.assertIs(self.app._view, view)

    def test_one_copy_does_not_cancel_the_pending_character_count(self):
        request = self.begin_writer_selection()

        self.assertTrue(self.app._check_text_selection_input(KeyboardGesture("kb:c+control")))

        self.assertIs(self.app._text_selection, request)
        self.complete_uno_count(19871)
        self.spoken.assert_called_once_with(19871)

    def test_caret_movement_cancels_the_pending_count(self):
        self.begin_writer_selection()

        self.assertTrue(self.app._check_text_selection_input(KeyboardGesture("kb:rightArrow")))

        self.assertIsNone(self.app._text_selection)

    def test_queued_app_command_uses_browse_when_the_live_mode_changes(self):
        gesture = SimpleNamespace(send=Mock())
        command = self.app.getScript(gesture)
        self.focus.treeInterceptor.passThrough = False

        command(gesture)

        self.focus.treeInterceptor.select_all_in_browse.assert_called_once_with()
        gesture.send.assert_not_called()
        self.assertIsNone(self.app._text_selection)

    def test_uncached_writer_title_also_identifies_a_paragraph_without_browse_mode(self):
        self.app.kind = self.app.writer_root = self.app.window = None
        self.focus.treeInterceptor = None

        self.assertEqual(self.app.getScript(SimpleNamespace()), self.app.script_officeSelectText)
        self.window_kind.assert_called_with(self.window)

    def test_keeps_a_real_calc_grid_after_leaving_writer(self):
        self.app.script_officeSelectText(SimpleNamespace(send=Mock()))
        self.window_kind.return_value = "calc"

        self.gain_focus(SimpleNamespace(windowHandle=self.window + 1, windowClassName=FRAME, role=TABLE_CELL))

        self.assertTrue(self.app.is_grid)
        self.assertIsNone(self.app._text_selection)

    def begin_writer_selection(self):
        self.app.script_officeSelectText(SimpleNamespace(send=Mock()))
        request = self.app._text_selection
        _delay, read, *args = self.call_later.call_args[0]
        read(*args)
        return request

    def complete_uno_count(self, count):
        _read, is_current, completed = self.app.office_background.submit.call_args[0]
        self.assertTrue(is_current())
        completed(count)

    def test_collapsed_uno_range_retries_and_reports_the_late_whole_document_count(self):
        request = self.begin_writer_selection()

        self.complete_uno_count(0)

        self.spoken.assert_not_called()
        self.message.assert_not_called()
        self.assertTrue(self.app.text_selection_pending(self.window))
        _delay, retry, *args = self.call_later.call_args[0]
        self.assertEqual(retry, self.app._fetch_writer_selection)
        retry(*args)
        self.focus.selection = "The beginning of a much longer selection"
        self.complete_uno_count(15327)

        self.spoken.assert_called_once_with(15327)
        self.message.assert_not_called()
        self.app._scan_writer_selection.assert_not_called()
        self.assertIsNone(self.app._text_selection)
        self.assertIs(self.app._reported_writer_selection, request)

    def test_confirmed_empty_document_announces_zero_without_retrying(self):
        self.focus.IAccessibleTextObject.nCharacters = 0
        self.begin_writer_selection()

        self.complete_uno_count(0)

        self.spoken.assert_called_once_with(0)
        self.app.office_background.submit.assert_called_once()
        callbacks = [call[0][1] for call in self.call_later.call_args_list]
        self.assertEqual(callbacks.count(self.app._fetch_writer_selection), 1)

    def test_browse_mode_dispatch_leaves_ctrl_a_to_the_virtual_document(self):
        self.focus.treeInterceptor.passThrough = False

        self.assertIsNone(self.app.getScript(SimpleNamespace()))


if __name__ == "__main__":
    unittest.main()
