"""Exercise Writer's deferred NVDA callbacks with a controlled event ordering."""

import ast
from collections import deque
from pathlib import Path
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
from urllib.parse import urlsplit
from urllib.request import url2pathname


SOURCE = Path(__file__).resolve().parents[1] / "addon/appModules/libreofficeEnchanced/writerModel.py"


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
            "script": lambda **kwargs: lambda method: method,
            "sayAll": SimpleNamespace(SayAllHandler=self.say_all, CURSOR=SimpleNamespace(CARET=object())),
            "SymphonyDocumentTextInfo": lambda *_args: native_text,
            "textInfos": SimpleNamespace(POSITION_CARET=object()),
            "IA2": SimpleNamespace(IAccessibleHypertext=object()),
            "OFFICE_ERRORS": (LookupError, OSError),
        }
        self.cache_key = object()
        self.cancel_selection = Mock()
        module = SimpleNamespace(
            writer_worker=self.worker,
            writer_cache_key=Mock(return_value=self.cache_key),
            cancel_writer_selection=self.cancel_selection,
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
        self.cancel_selection.assert_called_once_with()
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
        self.cancel_selection.assert_not_called()
        self.assertTrue(self.writer._check_pending_browse(KeyboardGesture("kb:nvda+space")))
        self.cancel_selection.assert_called_once_with()

        self.assertTrue(read.is_current())
        self.assertFalse(self.callbacks)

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
