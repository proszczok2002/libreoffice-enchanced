"""Exercise Writer's deferred NVDA callbacks with a controlled event ordering."""

import ast
from collections import deque
from pathlib import Path
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock


SOURCE = Path(__file__).resolve().parents[1] / "addon/appModules/libreofficeEnchanced/writerModel.py"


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

        # Only load the controller class. NVDA supplies the speech, wx and COM
        # dependencies in the native integration tests.
        parsed = ast.parse(SOURCE.read_text(encoding="utf-8"))
        parsed.body = [
            node for node in parsed.body if isinstance(node, ast.ClassDef) and node.name == "WriterBrowseMode"
        ]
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
        exec(compile(parsed, str(SOURCE), "exec"), namespace)
        root = SimpleNamespace(appModule=SimpleNamespace(office_background=self.worker))
        self.writer = namespace["WriterBrowseMode"](root)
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


if __name__ == "__main__":
    unittest.main()
