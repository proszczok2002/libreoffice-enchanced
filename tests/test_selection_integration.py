"""Check Writer selection delivery and startup focus against the real callbacks."""

import ast
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from test_edit_feedback import Paragraph, Role, helpers
from test_writer_selection import Proxy, Range, STRUCTURAL_SELECTION, controller_with_ranges, count_writer_selection


ADDON = Path(__file__).resolve().parents[1] / "addon"


def methods(source, class_name, names, namespace):
    parsed = ast.parse(source.read_text(encoding="utf-8"))
    class_node = next(node for node in parsed.body if isinstance(node, ast.ClassDef) and node.name == class_name)
    parsed.body = [node for node in class_node.body if isinstance(node, ast.FunctionDef) and node.name in names]
    exec(compile(parsed, str(source), "exec"), namespace)
    return {name: namespace[name] for name in names}


class WriterSelectionIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.timers = []
        self.deliveries = []
        self.request = (27, object())
        self.office = object()
        self.spoken = Mock()
        self.focus = SimpleNamespace(
            windowHandle=27, flowsFrom=None, flowsTo=None,
            IAccessibleTextObject=SimpleNamespace(nCharacters=0),
        )
        source = ADDON / "appModules/libreofficeEnchanced/__init__.py"
        bindings = methods(source, "AppModule", {
            "_announce_selection_count", "_count_editor_selection", "_fetch_writer_selection",
            "_release_reported_writer_selection", "_report_writer_selection", "script_officeSelectText",
        }, {
            "core": SimpleNamespace(callLater=lambda *args: self.timers.append(args)),
            "api": SimpleNamespace(getFocusObject=lambda: self.focus),
            "WriterBrowseMode": type("WriterBrowseMode", (), {}),
            "speak_selection_count": self.spoken,
            "count_writer_selection": count_writer_selection,
            "STRUCTURAL_SELECTION": STRUCTURAL_SELECTION,
            "EDIT_ERRORS": (AttributeError, OSError),
            "compound_text_editor": helpers["compound_text_editor"],
            "accessible_selection_count": helpers["accessible_selection_count"],
            "selected_text": Mock(return_value=""),
            "script": lambda **kwargs: lambda method: method,
        })
        self.office_worker_complete = methods(source.with_name("office.py"), "OfficeWorker", {"_complete"}, {
            "queueHandler": SimpleNamespace(
                eventQueue=self.deliveries,
                queueFunction=lambda queue, callback, value: queue.append((callback, value)),
            ),
            "log": Mock(),
        })["_complete"]
        self.app = type("AppModule", (), bindings)()
        self.focus.appModule = self.app
        self.focus.treeInterceptor = None
        self.app._text_selection = self.request
        self.app._reported_writer_selection = None
        self.app._view = object()
        self.app._is_writer_selection = Mock(return_value=True)
        self.app._writer_selection_focus = Mock(return_value=self.focus)
        self.app._selection_feedback_focus = Mock(return_value=self.focus)
        self.app._current_document = Mock()
        self.app._scan_writer_selection = Mock()
        self.app.office_background = SimpleNamespace(_closed=False, submit=Mock())

    def complete(self, controller, before_deliver=None):
        args, _kwargs = self.app.office_background.submit.call_args
        action, is_current, completed = args
        self.app._current_document.reset_mock()
        self.app._current_document.return_value = SimpleNamespace(controller=controller)
        result = action(self.office)
        self.app._current_document.assert_called_once_with(self.office, "writer", self.request[0])
        self.office_worker_complete(self.app.office_background, is_current, completed, result)
        deliver, value = self.deliveries.pop()
        if before_deliver is not None:
            before_deliver()
        deliver(value)

    def run_timer(self):
        _delay, callback, *args = self.timers.pop(0)
        callback(*args)

    def test_writer_waits_for_the_document_count_before_using_ia2(self):
        gesture = SimpleNamespace(send=Mock())
        self.app.script_officeSelectText(gesture)
        gesture.send.assert_called_once_with()
        self.request = self.app._text_selection
        self.run_timer()

        self.app._scan_writer_selection.assert_not_called()
        self.assertTrue(self.timers)
        self.assertGreaterEqual(min(delay for delay, *_ in self.timers), 13000)
        self.complete(controller_with_ranges(Range("partial"), view_text="ab\r\ncd"))
        self.run_timer()
        self.spoken.assert_called_once_with(5)
        self.app._scan_writer_selection.assert_not_called()

    def test_a_hung_bridge_expires_without_announcing_an_ia2_partial_count(self):
        self.app._fetch_writer_selection(self.request)

        self.run_timer()

        self.app._scan_writer_selection.assert_not_called()
        self.spoken.assert_not_called()
        self.assertIsNone(self.app._text_selection)

    def test_unavailable_uno_retries_before_starting_the_fallback_only_once(self):
        self.app._fetch_writer_selection(self.request)
        for _attempt in range(3):
            self.complete(Proxy(getSelection=lambda: None))
            self.app._scan_writer_selection.assert_not_called()
            self.assertEqual(len(self.timers), 2)
            _delay, retry, *args = self.timers.pop()
            retry(*args)

        self.complete(Proxy(getSelection=lambda: None))

        self.app._scan_writer_selection.assert_called_once_with(self.request)
        self.spoken.assert_not_called()
        self.assertEqual(len(self.timers), 1)

    def test_delayed_count_survives_focus_on_a_non_text_object_in_the_same_window(self):
        self.app._fetch_writer_selection(self.request)
        self.app._writer_selection_focus.return_value = None

        self.complete(controller_with_ranges(Range("not the full selection"), view_text="ab\r\ncd"))

        self.spoken.assert_called_once_with(5)
        self.assertIsNone(self.app._text_selection)

    def test_delayed_count_is_not_announced_after_focus_leaves_the_window(self):
        self.app._fetch_writer_selection(self.request)
        self.focus.windowHandle += 1

        self.complete(controller_with_ranges(Range("previous Writer document"), view_text="previous"))

        self.spoken.assert_not_called()
        self.assertIsNone(self.app._text_selection)

    def test_table_selection_does_not_trigger_a_partial_text_count(self):
        self.app._fetch_writer_selection(self.request)
        selection = Proxy(getSupportedServiceNames=lambda: ("com.sun.star.text.TextTableCursor",))
        self.complete(Proxy(getSelection=lambda: selection))
        self.run_timer()

        self.app._scan_writer_selection.assert_not_called()
        self.spoken.assert_not_called()
        self.assertIsNone(self.app._text_selection)

    def test_terminal_result_from_a_preceding_selection_cannot_clear_a_new_request(self):
        self.app._fetch_writer_selection(self.request)
        selection = Proxy(getSupportedServiceNames=lambda: ("com.sun.star.text.TextTableCursor",))
        next_request = (self.request[0], object())
        self.complete(
            Proxy(getSelection=lambda: selection),
            before_deliver=lambda: setattr(self.app, "_text_selection", next_request),
        )
        self.run_timer()

        self.assertIs(self.app._text_selection, next_request)
        self.app._scan_writer_selection.assert_not_called()
        self.spoken.assert_not_called()

    def test_count_from_an_old_view_cannot_reach_speech(self):
        self.app._fetch_writer_selection(self.request)
        self.complete(
            controller_with_ranges(Range("old window"), view_text="old window"),
            before_deliver=lambda: setattr(self.app, "_view", object()),
        )
        self.run_timer()
        self.app._scan_writer_selection.assert_not_called()
        self.spoken.assert_not_called()

    def test_verified_empty_document_announces_zero(self):
        self.app._fetch_writer_selection(self.request)
        self.complete(controller_with_ranges(Range("", start=1, end=1), view_text=""))
        self.spoken.assert_called_once_with(0)
        self.assertIsNone(self.app._text_selection)

    def shape_paragraph(self, parent, text):
        paragraph = Paragraph(text)
        paragraph.role = Role.PARAGRAPH
        paragraph.parent = parent
        paragraph.windowHandle = self.request[0]
        info = SimpleNamespace(text=text, isCollapsed=False, compareEndPoints=lambda *args: 0)
        paragraph.makeTextInfo = lambda position: info
        return paragraph

    def test_focus_can_move_between_paragraphs_within_the_same_shape(self):
        shape = SimpleNamespace(role=Role.SHAPE)
        first = self.shape_paragraph(shape, "ab")
        second = self.shape_paragraph(shape, "cd")
        shape.children = [first, second]
        self.app._selection_feedback_focus.return_value = second

        self.app._count_editor_selection(self.request, first)

        self.spoken.assert_called_once_with(5)

    def test_focus_cannot_move_to_another_shape_in_the_same_window(self):
        first_shape = SimpleNamespace(role=Role.SHAPE, name="First")
        second_shape = SimpleNamespace(role=Role.SHAPE, name="Second")
        first = self.shape_paragraph(first_shape, "abc")
        second = self.shape_paragraph(second_shape, "def")
        first_shape.children = [first]
        second_shape.children = [second]
        self.app._selection_feedback_focus.return_value = second

        self.app._count_editor_selection(self.request, first)

        self.spoken.assert_not_called()
        self.assertIsNone(self.app._text_selection)


class StartupFocusIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.module = object()
        self.focus = SimpleNamespace(appModule=self.module, windowHandle=27)
        self.fresh = SimpleNamespace(appModule=self.module, windowHandle=27)
        self.api = SimpleNamespace(
            getFocusObject=Mock(return_value=self.focus),
            getDesktopObject=Mock(return_value=SimpleNamespace(objectWithFocus=Mock(return_value=self.fresh))),
        )
        self.events = Mock()
        source = ADDON / "globalPlugins/libreofficeEnchanced/__init__.py"
        refresh = methods(source, "GlobalPlugin", {"_refresh_adopted_focus"}, {
            "api": self.api, "eventHandler": self.events,
        })
        self.plugin = type("GlobalPlugin", (), refresh)()
        self.plugin._registered = True

    def test_requeues_a_fresh_object_only_for_the_existing_adopted_focus(self):
        self.plugin._refresh_adopted_focus([self.module])
        self.events.queueEvent.assert_called_once_with("gainFocus", self.fresh)

    def test_does_not_refresh_focus_for_an_unrelated_application(self):
        self.plugin._refresh_adopted_focus([object()])
        self.api.getDesktopObject.assert_not_called()
        self.events.queueEvent.assert_not_called()

    def test_does_not_take_focus_from_another_window_in_the_same_process(self):
        self.fresh.windowHandle = 28
        self.plugin._refresh_adopted_focus([self.module])
        self.events.queueEvent.assert_not_called()

    def test_does_not_take_focus_if_nvda_focus_moves_during_the_probe(self):
        replacement = SimpleNamespace(appModule=object(), windowHandle=28)
        self.api.getFocusObject.side_effect = [self.focus, replacement]
        self.plugin._refresh_adopted_focus([self.module])
        self.events.queueEvent.assert_not_called()
