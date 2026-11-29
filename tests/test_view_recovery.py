"""Check that failed LibreOffice reads can be retried without skipping content."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from test_office_worker import load_class


class CalcRecoveryTests(unittest.TestCase):
    def setUp(self):
        calc_type = load_class("calc.py", "CalcAccess", {
            "_": lambda text: text,
            "selected_coordinates": lambda document: (0, 0),
        })
        self.calc = calc_type()
        size = SimpleNamespace(getCount=lambda: 10)
        self.sheet = SimpleNamespace(getColumns=lambda: size, getRows=lambda: size)
        self.key = (101, "book.ods", "Sheet1")
        self.calc._context = Mock(return_value=(self.sheet, self.key))

    def test_failed_initial_cell_keeps_focus_mode(self):
        self.calc.cell_message = Mock(side_effect=[OSError("bridge lost"), "A1"])

        with self.assertRaises(OSError):
            self.calc.toggle_review(None, 101)

        self.assertFalse(self.calc.active_review(101))
        self.assertEqual(self.calc.toggle_review(None, 101), ("Browse mode", "A1"))
        self.assertEqual(self.calc.review, (self.key, 0, 0))

    def test_failed_read_of_next_cell_does_not_skip_it_on_retry(self):
        self.calc.review = self.key, 0, 0
        self.calc.cell_message = Mock(side_effect=[OSError("bridge lost"), "B1"])

        with self.assertRaises(OSError):
            self.calc.move(None, 101, 1, 0)

        self.assertEqual(self.calc.review, (self.key, 0, 0))
        self.assertEqual(self.calc.move(None, 101, 1, 0), "B1")
        self.calc.cell_message.assert_called_with(self.sheet, self.key, 1, 0)
        self.assertEqual(self.calc.review, (self.key, 1, 0))


class SlideRecoveryTests(unittest.TestCase):
    def setUp(self):
        shape = SimpleNamespace(getShapeType=lambda: "TextShape")
        page = SimpleNamespace(getName=lambda: "Demo", getNotesPage=lambda: object())
        show = SimpleNamespace(getCurrentSlide=lambda: page, getCurrentSlideIndex=lambda: 0)
        self.document = SimpleNamespace(model=SimpleNamespace(getURL=lambda: "deck.odp"))
        self.shapes_in = Mock(side_effect=[OSError("bridge lost"), [shape]])
        self.slide_type = load_class("draw.py", "SlideSpeech", {
            "slide_show": lambda document: show,
            "shapes_in": self.shapes_in,
            "shape_text": lambda shape: "Some text",
            "_": lambda text: text,
        })

    def test_failed_slide_content_can_be_read_again(self):
        speech = self.slide_type()

        with self.assertRaises(OSError):
            speech.read(self.document)

        self.assertEqual(speech.read(self.document), "Slide 1, Demo\nSome text")
        self.assertIsNone(speech.read(self.document))

    def test_failed_slide_notes_can_be_read_again(self):
        speech = self.slide_type()
        speech.notes = True

        with self.assertRaises(OSError):
            speech.read(self.document)

        self.assertEqual(speech.read(self.document), "Some text")
        self.assertIsNone(speech.read(self.document))

    def test_failed_toggle_can_be_retried(self):
        speech = self.slide_type()

        with self.assertRaises(OSError):
            speech.toggle(self.document)

        self.assertFalse(speech.notes)
        self.assertEqual(speech.toggle(self.document), ("Speaker notes", "Some text"))
        self.assertTrue(speech.notes)


if __name__ == "__main__":
    unittest.main()
