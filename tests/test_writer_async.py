"""Exercise Writer's deferred NVDA callbacks with a controlled event ordering."""

import ast
from collections import deque
from inspect import signature
from pathlib import Path
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
from urllib.parse import urlsplit
from urllib.request import url2pathname


SOURCE = Path(__file__).resolve().parents[1] / "addon/appModules/libreofficeEnchanced/writerModel.py"
APP_MODULE_SOURCE = SOURCE.with_name("__init__.py")


def record_script_binding(**kwargs):
    def decorate(method):
        method.test_gesture = kwargs.get("gesture")
        return method
    return decorate

def writer_class(name, namespace):
    # Stub NVDA and UNO dependencies while running the actual controller logic.
    parsed = ast.parse(SOURCE.read_text(encoding="utf-8"))
    parsed.body = [
        node for node in parsed.body if isinstance(node, ast.ClassDef) and node.name == name
    ]
    exec(compile(parsed, str(SOURCE), "exec"), namespace)
    return namespace[name]


class BrowseMode:
    def __init__(self, obj):
        self.rootNVDAObject = obj
        self.story = None
        self.reviewOffsets = (0, 0)

    @property
    def passThrough(self):
        return self._passThrough

    @passThrough.setter
    def passThrough(self, state):
        self._set_passThrough(state)

    def _set_passThrough(self, state):
        self._passThrough = state


class KeyboardGesture:
    def __init__(self, identifier, is_modifier=False):
        self.normalizedIdentifiers = (identifier,)
        self.isModifier = is_modifier


class Worker:
    def __init__(self):
        self.jobs = deque()

    def submit(self, action, is_current, completed=None):
        self.jobs.append(SimpleNamespace(action=action, is_current=is_current, completed=completed))


class WriterAsyncTests(unittest.TestCase):
    def setUp(self):
        self.worker = Worker()
        self.timers = deque()
        self.callbacks = deque()
        self.focus = SimpleNamespace(treeInterceptor=None)
        self.spoken = Mock()
        self.position_all = object()
        self.count_selection = Mock()
        self.say_all = Mock()
        self.hyperlink = Mock()
        hypertext = Mock()
        hypertext.hyperlinkIndex.return_value = 0
        hypertext.hyperlink.return_value = self.hyperlink
        native_text = SimpleNamespace(
            NVDAObjectAtStart=SimpleNamespace(
                IAccessibleTextObject=SimpleNamespace(QueryInterface=lambda _interface: hypertext),
            ),
            _start=SimpleNamespace(_startOffset=0),
        )

        namespace = {
            "_": lambda text: text,
            "WriterElementsList": None,
            "Event": Event,
            "signature": signature,
            "StoryBrowseMode": BrowseMode,
            "SymphonyDocument": type("SymphonyDocument", (), {}),
            "api": SimpleNamespace(getFocusObject=lambda: self.focus),
            "pre_speechCanceled": Mock(),
            "inputCore": SimpleNamespace(decide_executeGesture=Mock()),
            "KeyboardInputGesture": KeyboardGesture,
            "queueHandler": SimpleNamespace(
                eventQueue=self.callbacks,
                queueFunction=lambda queue, callback, *args: queue.append((callback, args)),
            ),
            "core": SimpleNamespace(callLater=lambda _delay, callback, *args: self.timers.append((callback, args))),
            "browseMode": SimpleNamespace(reportPassThrough=Mock()),
            "ui": SimpleNamespace(message=self.spoken),
            "log": Mock(),
            "script": record_script_binding,
            "sayAll": SimpleNamespace(SayAllHandler=self.say_all, CURSOR=SimpleNamespace(CARET=object())),
            "SymphonyDocumentTextInfo": lambda *_args: native_text,
            "allowed": lambda *_args: True,
            "speak_selection_count": self.count_selection,
            "count_selected_characters": lambda text: len(text) - text.count("\r\n"),
            "textInfos": SimpleNamespace(POSITION_CARET=object(), POSITION_ALL=self.position_all),
            "IA2": SimpleNamespace(IAccessibleHypertext=object()),
            "OFFICE_ERRORS": (LookupError, OSError),
        }
        self.cache_key = object()
        module = SimpleNamespace(
            writer_worker=self.worker,
            writer_cache_key=Mock(return_value=self.cache_key),
            script_officeSelectText=Mock(),
        )
        root = SimpleNamespace(appModule=module)
        self.writer = writer_class("WriterBrowseMode", namespace)(root)
        self.focus.treeInterceptor = self.writer
        self.link = SimpleNamespace(start=0, end=6, target="https://example.invalid")
        self.story = SimpleNamespace(block_at=lambda _offset: SimpleNamespace(links=(self.link,)))

    def _open_browse(self):
        self.writer.toggle_mode()
        read = self.worker.jobs.popleft()
        self.assertTrue(read.is_current())
        read.completed((self.story, 0))
        self.assertFalse(self.writer.passThrough)
        self._run_timer()  # Progress notification for the completed load.

    def _run_timer(self):
        callback, args = self.timers.popleft()
        callback(*args)

    def test_second_toggle_cancels_a_queued_browse_result(self):
        self.writer.toggle_mode()
        read = self.worker.jobs.popleft()
        self.assertTrue(self.writer.passThrough)
        self.assertTrue(read.is_current())

        self.writer.toggle_mode()
        read.completed((self.story, 8))
        self._run_timer()

        self.assertFalse(read.is_current())
        self.assertTrue(self.writer.passThrough)
        self.assertIsNone(self.writer.story)
        self.spoken.assert_not_called()

    def test_ordinary_key_invalidates_a_browse_result_already_queued(self):
        self.writer.toggle_mode()
        read = self.worker.jobs.popleft()

        self.assertTrue(self.writer._check_pending_browse(KeyboardGesture("kb:h")))
        # The worker's completion was queued before the cancellation callback.
        read.completed((self.story, 6))
        callback, args = self.callbacks.popleft()
        callback(*args)

        self.assertTrue(self.writer.passThrough)
        self.assertIsNone(self.writer.story)
        self.assertFalse(read.is_current())

    def test_modifiers_and_the_mode_toggle_do_not_cancel_at_the_input_hook(self):
        self.writer.toggle_mode()
        read = self.worker.jobs.popleft()

        self.assertTrue(self.writer._check_pending_browse(KeyboardGesture("kb:shift", is_modifier=True)))
        self.assertTrue(self.writer._check_pending_browse(KeyboardGesture("kb:nvda+space")))

        self.assertTrue(read.is_current())
        self.assertFalse(self.callbacks)

    def test_select_all_preserves_full_virtual_range_and_repeats_its_count(self):
        self._open_browse()
        self.writer.story = SimpleNamespace(length=14, text="Alpha test\r\nz\n")
        full = object()
        self.writer.makeTextInfo = Mock(return_value=full)

        self.writer.script_selectAll(None)
        self.writer.script_selectAll(None)

        self.assertEqual(self.writer.script_selectAll.test_gesture, "kb:control+a")
        self.assertEqual(self.writer.script_reload.test_gesture, "kb:NVDA+f5")
        self.assertIs(self.writer.selection, full)
        self.writer.makeTextInfo.assert_called_with(self.position_all)
        self.assertEqual([args for args, _ in self.count_selection.call_args_list], [(12,), (12,)])

    def test_ctrl_a_during_browse_load_keeps_native_selection_available_for_copy(self):
        self.writer.toggle_mode()
        read = self.worker.jobs.popleft()
        gesture = KeyboardGesture("kb:control+a")

        self.assertTrue(self.writer._check_pending_browse(gesture))
        self.assertFalse(self.writer.select_all_in_browse())
        callback, args = self.callbacks.popleft()
        callback(*args)
        read.completed((self.story, 4))

        self.assertTrue(self.writer.passThrough)
        self.count_selection.assert_not_called()

    def test_queued_browse_ctrl_a_rechecks_mode_at_execution(self):
        self._open_browse()
        queued = self.writer.script_selectAll
        self.writer.toggle_mode()
        move = self.worker.jobs.popleft()
        move.completed(True)
        gesture = KeyboardGesture("kb:control+a")
        self.writer.makeTextInfo = Mock()

        queued(gesture)

        self.writer.rootNVDAObject.appModule.script_officeSelectText.assert_called_once_with(gesture)
        self.writer.makeTextInfo.assert_not_called()
        self.count_selection.assert_not_called()

    def test_queued_browse_ctrl_a_does_not_follow_focus_to_another_document(self):
        self._open_browse()
        self.focus.treeInterceptor = object()
        self.writer.makeTextInfo = Mock()

        self.writer.script_selectAll(KeyboardGesture("kb:control+a"))

        self.writer.rootNVDAObject.appModule.script_officeSelectText.assert_not_called()
        self.writer.makeTextInfo.assert_not_called()
        self.count_selection.assert_not_called()

    def test_selection_overlay_wraps_only_a_native_document(self):
        native_document, selection_document = object(), object()

        class NonDocument:
            @property
            def treeInterceptorClass(self):
                raise NotImplementedError

        class BuiltinApp:
            def event_NVDAObject_init(self, obj):
                if not isinstance(obj, NonDocument):
                    obj.treeInterceptorClass = native_document

        parsed = ast.parse(APP_MODULE_SOURCE.read_text(encoding="utf-8"))
        app = next(node for node in parsed.body if isinstance(node, ast.ClassDef) and node.name == "AppModule")
        app.body = [node for node in app.body if getattr(node, "name", None) == "event_NVDAObject_init"]
        scope = {
            "SofficeAppModule": BuiltinApp,
            "allowed": lambda *_args, **_kwargs: True,
            "is_writer_document": lambda _obj: False,
            "SymphonyDocument": native_document,
            "TextSelectionDocument": selection_document,
        }
        exec(compile(ast.Module(body=[app], type_ignores=[]), str(APP_MODULE_SOURCE), "exec"), scope)
        module = scope["AppModule"]()
        module.event_NVDAObject_init(NonDocument())
        document = SimpleNamespace()
        module.event_NVDAObject_init(document)
        self.assertIs(document.treeInterceptorClass, selection_document)

    def test_late_writer_events_are_suppressed_in_the_counted_window_until_release(self):
        parsed = ast.parse(APP_MODULE_SOURCE.read_text(encoding="utf-8"))
        app = next(node for node in parsed.body if isinstance(node, ast.ClassDef) and node.name == "AppModule")
        names = {"text_selection_pending", "_release_reported_writer_selection"}
        app.body = [node for node in app.body if getattr(node, "name", None) in names]
        scope = {"SofficeAppModule": object}
        exec(compile(ast.Module(body=[app], type_ignores=[]), str(APP_MODULE_SOURCE), "exec"), scope)
        module = scope["AppModule"]()
        request = (23, object())
        module._text_selection = None
        module._reported_writer_selection = request

        self.assertFalse(module.text_selection_pending(23))
        self.assertTrue(module.text_selection_pending(23, include_reported=True))
        self.assertFalse(module.text_selection_pending(24, include_reported=True))
        module._release_reported_writer_selection((23, object()))
        self.assertTrue(module.text_selection_pending(23, include_reported=True))
        module._release_reported_writer_selection(request)
        self.assertFalse(module.text_selection_pending(23, include_reported=True))

    def test_pending_native_select_all_is_canceled_by_the_next_key(self):
        parsed = ast.parse(APP_MODULE_SOURCE.read_text(encoding="utf-8"))
        app = next(node for node in parsed.body if isinstance(node, ast.ClassDef) and node.name == "AppModule")
        method = next(node for node in app.body if isinstance(node, ast.FunctionDef)
                      and node.name == "_check_text_selection_input")
        scope = {"KeyboardInputGesture": KeyboardGesture, "COPY_TEXT_GESTURE": "kb:c+control"}
        exec(compile(ast.Module(body=[method], type_ignores=[]), str(APP_MODULE_SOURCE), "exec"), scope)
        check = scope[method.name]
        marker = object()
        app_module = SimpleNamespace(_text_selection=marker, _reported_writer_selection=marker)
        self.assertTrue(check(app_module, KeyboardGesture("kb:shift", is_modifier=True)))
        self.assertIs(app_module._text_selection, marker)
        self.assertIs(app_module._reported_writer_selection, marker)
        self.assertTrue(check(app_module, KeyboardGesture("kb:h")))
        self.assertIsNone(app_module._text_selection)
        self.assertIsNone(app_module._reported_writer_selection)

    def test_refocusing_does_not_resurrect_a_canceled_browse_load(self):
        self.writer.toggle_mode()
        first_read = self.worker.jobs.popleft()
        self.writer.event_treeInterceptor_loseFocus()
        release = self.worker.jobs.popleft()
        self.writer.toggle_mode()
        second_read = self.worker.jobs.popleft()

        first_read.completed((self.story, 20))
        self.assertTrue(self.writer.passThrough)
        self.assertTrue(second_read.is_current())
        self.assertTrue(release.is_current())
        second_read.completed((self.story, 4))
        self.assertFalse(self.writer.passThrough)
        self.assertEqual(self.writer.reviewOffsets, (4, 4))

    def test_stopping_speech_suppresses_a_late_say_all_fallback(self):
        self.writer.read_from_edit_caret()
        read = self.worker.jobs.popleft()
        self.writer._speech_canceled()

        read.completed(None)
        self._run_timer()

        self.assertFalse(read.is_current())
        self.say_all.readText.assert_not_called()
        self.spoken.assert_not_called()

    def test_say_all_dispatches_through_either_nvda_api(self):
        received = []
        def legacy_read(cursor, start, next_line, shouldUpdateCaret=True):
            received.append((cursor, start, next_line, shouldUpdateCaret))

        def modern_read(cursor, start, next_line, shouldUpdateCaret=True, startedFromScript=False):
            received.append((cursor, start, next_line, shouldUpdateCaret, startedFromScript))

        for read in (legacy_read, modern_read):
            self.say_all.readText = read
            self.writer._read_text("table", 17, "next", shouldUpdateCaret=True)
        self.assertEqual(received, [("table", 17, "next", True), ("table", 17, "next", True, True)])

    def test_legacy_speech_cancel_key_invalidates_a_queued_read_result(self):
        namespace = self.writer._check_pending_browse.__globals__
        namespace["pre_speechCanceled"] = None
        namespace["inputCore"].InputGesture = SimpleNamespace(SPEECHEFFECT_CANCEL="cancel")
        gesture = KeyboardGesture("kb:control", is_modifier=True)
        gesture.speechEffectWhenExecuted = "cancel"
        self.writer.read_from_edit_caret()
        read = self.worker.jobs.popleft()

        self.assertTrue(self.writer._check_pending_browse(gesture))
        read.completed(None)
        callback, args = self.callbacks.popleft()
        callback(*args)
        self._run_timer()

        self.assertFalse(read.is_current())
        self.say_all.readText.assert_not_called()
        self.spoken.assert_not_called()

    def test_leaving_browse_prevents_a_pending_native_link_activation(self):
        self._open_browse()
        self.writer._activatePosition()
        activate = self.worker.jobs.popleft()
        activate.completed((True, False))

        self.writer.toggle_mode()
        focus_move = self.worker.jobs.popleft()
        self._run_timer()

        self.hyperlink.doAction.assert_not_called()
        self.assertTrue(focus_move.is_current())
        focus_move.completed(True)
        self.assertTrue(self.writer.passThrough)

    def test_old_native_link_destination_cannot_cancel_the_mode_switch(self):
        self._open_browse()
        self.writer._activatePosition()
        activate = self.worker.jobs.popleft()
        activate.completed((True, True))
        self._run_timer()
        self.hyperlink.doAction.assert_called_once_with(0)

        self.writer.toggle_mode()
        focus_move = self.worker.jobs.popleft()
        self._run_timer()

        self.assertTrue(focus_move.is_current())
        self.assertFalse(self.worker.jobs)
        focus_move.completed(True)
        self.assertTrue(self.writer.passThrough)


class WriterPreparedSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.key = object()
        self.clock = 0
        self.undo_manager = SimpleNamespace(isRedoPossible=Mock(return_value=False))
        self.model = SimpleNamespace(
            getUndoManager=Mock(return_value=self.undo_manager),
            isModified=Mock(return_value=False),
            getURL=Mock(return_value="file:///C:/synthetic.odt"),
        )
        self.document = SimpleNamespace(kind="writer", model=self.model)
        self.file_state = SimpleNamespace(st_ino=1, st_size=500, st_mtime_ns=2, st_ctime_ns=3)
        self.build = Mock(side_effect=lambda document, _current: SimpleNamespace(
            document=document, story=object(), view_offset=Mock(return_value=17),
        ))
        connection = writer_class("WriterOfficeConnection", {
            "OfficeConnection": type("OfficeConnection", (), {"__init__": lambda self, _pid: None}),
            "WriterDocument": self.build,
            "OFFICE_ERRORS": (AttributeError, OSError),
            "monotonic": lambda: self.clock,
            "log": Mock(),
            "Path": Mock(return_value=SimpleNamespace(stat=lambda: self.file_state)),
            "urlsplit": urlsplit,
            "url2pathname": url2pathname,
        })
        self.office = connection(1)
        self.office.current = Mock(return_value=self.document)

    @staticmethod
    def _current():
        return True

    def _prepare(self):
        self.office.prepare_writer(self.key, self._current)

    def _read(self, *, refresh=False):
        return self.office.read_writer(object(), True, self._current, cache_key=self.key, refresh=refresh)

    def test_opening_a_prepared_saved_document_reuses_the_story_and_maps_the_live_caret(self):
        self._prepare()
        controller = SimpleNamespace(kind="writer", model=self.model)
        self.office.current.return_value = controller

        story, offset = self._read()

        self.build.assert_called_once()
        self.assertEqual(offset, 17)
        writer = next(iter(self.office.writer_documents.values()))
        self.assertIs(writer.story, story)
        self.assertIs(writer.document, controller)
        writer.view_offset.assert_called_once_with(self._current)

    def test_modified_document_skips_the_prepared_story(self):
        self._prepare()
        self.model.isModified.return_value = True

        self._read()

        self.assertEqual(self.build.call_count, 2)

    def test_undo_back_to_saved_state_skips_the_prepared_story(self):
        self._prepare()
        self.undo_manager.isRedoPossible.return_value = True

        self._read()

        self.assertEqual(self.build.call_count, 2)

    def test_saved_file_revision_change_skips_the_prepared_story(self):
        self._prepare()
        self.file_state.st_mtime_ns += 1

        self._read()

        self.assertEqual(self.build.call_count, 2)

    def test_document_modified_while_preparing_is_not_cached(self):
        self.model.isModified.side_effect = [False, True]
        self._prepare()
        self.model.isModified.side_effect = None

        self._read()

        self.assertEqual(self.build.call_count, 2)

    def test_preparation_checks_for_edits_at_most_every_quarter_second(self):
        create_story = self.build.side_effect

        def edit_while_building(document, still_saved):
            self.model.isModified.return_value = True
            self.clock = 0.249
            self.assertTrue(still_saved())
            self.model.isModified.assert_called_once()

            self.clock = 0.251
            self.assertFalse(still_saved())
            self.clock = 0.600
            self.assertFalse(still_saved())
            self.assertEqual(self.model.isModified.call_count, 2)
            return create_story(document, still_saved)

        self.build.side_effect = edit_while_building
        self._prepare()

        self.assertIsNone(self.office._prepared)

    def test_manual_refresh_rebuilds_and_replaces_the_prepared_story(self):
        self._prepare()
        initial_story, _ = self._read()

        refreshed_story, _ = self._read(refresh=True)
        repeated_story, _ = self._read()

        self.assertEqual(self.build.call_count, 2)
        self.assertIsNot(refreshed_story, initial_story)
        self.assertIs(repeated_story, refreshed_story)


if __name__ == "__main__":
    unittest.main()
