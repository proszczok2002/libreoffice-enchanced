"""Verify Writer's focus speech around accessible paragraph changes."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call

from test_writer_async import writer_class


class SelectionFeedback:
    def _suppress_selection_focus(self):
        return False


class SymphonyText:
    def reportFocus(self):
        self.native_focus()

    def _caretScriptPostMovedHelper(self, speakUnit, gesture, info=None):
        self.native_move(speakUnit, gesture, info)


class KeyboardGesture:
    def __init__(self, main_key, modifiers=()):
        self.mainKeyName = main_key
        self.modifiers = frozenset(modifiers)


class WriterFocusSpeechTests(unittest.TestCase):
    def setUp(self):
        self.caret_reason = object()
        self.selection_position = object()
        self.formatting = {"reportHeadings": True}
        self.role = SimpleNamespace(HEADING="heading", PARAGRAPH="paragraph")
        self.say_all = Mock()
        self.say_all.isRunning.return_value = False
        self.speech = Mock()
        self.position_details = Mock(return_value=["nagłówek poziom 2"])
        self.text_speech = Mock(return_value=iter([["Przykładowy nagłówek"]]))
        self.events = SimpleNamespace(lastQueuedFocusObject=None, isPendingEvents=Mock(return_value=False))
        self.app_module = SimpleNamespace(editing_writer=Mock(return_value=True))
        self.writer_class = writer_class(
            "WriterEditingText",
            {
                "TextSelectionFeedback": SelectionFeedback,
                "SymphonyText": SymphonyText,
                "KeyboardInputGesture": KeyboardGesture,
                "eventHandler": self.events,
                "config": SimpleNamespace(conf={"documentFormatting": self.formatting}),
                "textInfos": SimpleNamespace(
                    POSITION_SELECTION=self.selection_position, UNIT_CHARACTER="character", UNIT_LINE="line",
                ),
                "controlTypes": SimpleNamespace(OutputReason=SimpleNamespace(CARET=self.caret_reason)),
                "Role": self.role,
                "sayAll": SimpleNamespace(SayAllHandler=self.say_all),
                "speech": self.speech,
                "getPropertiesSpeech": self.position_details,
                "getTextInfoSpeech": self.text_speech,
                "OFFICE_ERRORS": (OSError,),
                "log": Mock(),
            },
        )
        self.old = self.make_writer(self.role.PARAGRAPH)
        self.new = self.make_writer(self.role.HEADING)
        self.events.lastQueuedFocusObject = self.new
        self.events.isPendingEvents.return_value = True

    def make_writer(self, role):
        obj = self.writer_class()
        obj.appModule = self.app_module
        obj.windowHandle = 10
        obj.role = role
        obj.positionInfo = {"level": 2} if role == self.role.HEADING else {}
        obj.text_info = SimpleNamespace(text="Przykładowy nagłówek", isCollapsed=True, expand=Mock())
        obj.makeTextInfo = Mock(return_value=obj.text_info)
        obj.native_focus = Mock()
        obj.native_move = Mock()
        return obj

    def test_heading_level_and_text_use_a_single_speech_sequence(self):
        self.new.reportFocus()

        self.new.makeTextInfo.assert_called_once_with(self.selection_position)
        self.new.text_info.expand.assert_called_once_with("line")
        self.position_details.assert_called_once_with(
            reason=self.caret_reason, role=self.role.HEADING, positionInfo_level=2,
        )
        self.text_speech.assert_called_once_with(self.new.text_info, unit="line", reason=self.caret_reason)
        self.speech.speak.assert_called_once_with(["nagłówek poziom 2", "Przykładowy nagłówek"])
        self.speech.speakTextInfo.assert_not_called()

    def test_heading_prefix_only_applies_to_the_first_sequence(self):
        continuation = object()
        self.text_speech.return_value = iter([["First"], [continuation, "Next"]])

        self.new.reportFocus()

        self.assertEqual(self.speech.speak.call_args_list, [
            call(["nagłówek poziom 2", "First"]), call([continuation, "Next"]),
        ])

    def test_disabling_heading_reporting_keeps_native_line_speech(self):
        self.formatting["reportHeadings"] = False

        self.new.reportFocus()

        self.new.text_info.expand.assert_called_once_with("line")
        self.speech.speakTextInfo.assert_called_once_with(self.new.text_info, unit="line", reason=self.caret_reason)
        self.position_details.assert_not_called()
        self.text_speech.assert_not_called()
        self.speech.speak.assert_not_called()

    def test_horizontal_character_movement_speaks_the_target_character_once(self):
        for arrow in ("rightArrow", "leftArrow"):
            with self.subTest(arrow=arrow):
                self.new = self.make_writer(self.role.PARAGRAPH)
                self.events.lastQueuedFocusObject = self.new
                self.events.isPendingEvents.reset_mock()
                self.speech.reset_mock()

                self.old._caretScriptPostMovedHelper("character", KeyboardGesture(arrow))
                self.events.isPendingEvents.assert_called_once_with("gainFocus", self.new)
                self.old.native_move.assert_not_called()
                self.speech.clearTypedWordBuffer.assert_called_once_with()
                self.speech.speakTextInfo.assert_not_called()

                self.new.reportFocus()
                self.new.reportFocus()

                self.assertEqual(self.new.text_info.expand.call_args_list, [call("character"), call("line")])
                self.assertEqual(self.speech.speakTextInfo.call_args_list, [
                    call(self.new.text_info, unit="character", reason=self.caret_reason),
                    call(self.new.text_info, unit="line", reason=self.caret_reason),
                ])

    def test_character_movement_into_heading_does_not_repeat_the_heading_level(self):
        self.old._caretScriptPostMovedHelper("character", KeyboardGesture("rightArrow"))

        self.new.reportFocus()

        self.new.text_info.expand.assert_called_once_with("character")
        self.speech.speakTextInfo.assert_called_once_with(
            self.new.text_info, unit="character", reason=self.caret_reason,
        )
        self.position_details.assert_not_called()
        self.speech.speak.assert_not_called()

    def test_movement_without_a_matching_pending_focus_keeps_native_caret_handling(self):
        other_window = self.make_writer(self.role.PARAGRAPH)
        other_window.windowHandle += 1
        other_module = self.make_writer(self.role.PARAGRAPH)
        other_module.appModule = SimpleNamespace()
        gesture = KeyboardGesture("rightArrow")
        for target, pending in (
            (None, False),
            (self.old, True),
            (object(), True),
            (other_window, True),
            (other_module, True),
            (self.new, False),
        ):
            with self.subTest(target=target, pending=pending):
                self.events.lastQueuedFocusObject = target
                self.events.isPendingEvents.return_value = pending
                self.old.native_move.reset_mock()

                self.old._caretScriptPostMovedHelper("character", gesture)

                self.old.native_move.assert_called_once_with("character", gesture, None)
                self.assertFalse(hasattr(target, "_writer_focus_unit"))
                self.speech.clearTypedWordBuffer.assert_not_called()

    def test_available_native_caret_avoids_handoff_even_with_pending_focus(self):
        gesture = KeyboardGesture("rightArrow")
        current_info = object()

        self.old._caretScriptPostMovedHelper("character", gesture, current_info)

        self.old.native_move.assert_called_once_with("character", gesture, current_info)
        self.events.isPendingEvents.assert_not_called()
        self.speech.clearTypedWordBuffer.assert_not_called()
        self.assertNotIn("_writer_focus_unit", vars(self.new))

    def test_only_plain_keyboard_left_or_right_character_moves_can_handoff(self):
        for gesture, unit in (
            (KeyboardGesture("rightArrow", {"control"}), "character"),
            (KeyboardGesture("leftArrow", {"shift"}), "character"),
            (KeyboardGesture("leftArrow", {"alt"}), "character"),
            (KeyboardGesture("upArrow"), "character"),
            (KeyboardGesture("rightArrow"), "word"),
            (KeyboardGesture("rightArrow"), "line"),
            (object(), "character"),
        ):
            with self.subTest(gesture=gesture, unit=unit):
                self.old.native_move.reset_mock()

                self.old._caretScriptPostMovedHelper(unit, gesture)

                self.old.native_move.assert_called_once_with(unit, gesture, None)
                self.assertNotIn("_writer_focus_unit", vars(self.new))
                self.events.isPendingEvents.assert_not_called()

    def test_browse_mode_keeps_native_focus_and_caret_handling(self):
        self.app_module.editing_writer.return_value = False
        gesture = KeyboardGesture("rightArrow")

        self.old._caretScriptPostMovedHelper("character", gesture)
        self.new.reportFocus()

        self.old.native_move.assert_called_once_with("character", gesture, None)
        self.new.native_focus.assert_called_once_with()
        self.events.isPendingEvents.assert_not_called()
        self.new.makeTextInfo.assert_not_called()
        self.assertEqual(self.speech.mock_calls, [])

    def test_selection_has_priority_over_a_queued_character(self):
        self.new.text_info.isCollapsed = False
        self.old._caretScriptPostMovedHelper("character", KeyboardGesture("rightArrow"))

        self.new.reportFocus()

        self.speech.speakPreselectedText.assert_called_once_with(self.new.text_info.text)
        self.new.text_info.expand.assert_not_called()
        self.speech.speakTextInfo.assert_not_called()
        self.assertNotIn("_writer_focus_unit", vars(self.new))

    def test_suppressed_selection_focus_does_not_leave_a_character_pending(self):
        self.new._suppress_selection_focus = Mock(return_value=True)
        self.old._caretScriptPostMovedHelper("character", KeyboardGesture("rightArrow"))

        self.new.reportFocus()

        self.new.makeTextInfo.assert_not_called()
        self.new.native_focus.assert_not_called()
        self.assertNotIn("_writer_focus_unit", vars(self.new))

    def test_say_all_does_not_speak_a_queued_character_or_leave_it_pending(self):
        self.say_all.isRunning.return_value = True
        self.old._caretScriptPostMovedHelper("character", KeyboardGesture("rightArrow"))

        self.new.reportFocus()

        self.new.makeTextInfo.assert_not_called()
        self.speech.speakTextInfo.assert_not_called()
        self.speech.speak.assert_not_called()
        self.assertNotIn("_writer_focus_unit", vars(self.new))


if __name__ == "__main__":
    unittest.main()
