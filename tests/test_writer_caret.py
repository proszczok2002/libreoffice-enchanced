"""Keep Writer review offsets aligned with UNO's Unicode character counts."""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from test_writer_async import writer_class


WriterDocument = writer_class("WriterDocument", {})


class WriterCaretTests(unittest.TestCase):
    def setUp(self):
        self.block = SimpleNamespace(start=11, text="a\U0001F407e\u0301\U0001F469\u200d\U0001F4BB tail")
        self.cursor = Mock()
        self.view_cursor = Mock()
        self.anchor = Mock()
        self.anchor.getText().createTextCursorByRange.return_value = self.cursor
        self.writer = object.__new__(WriterDocument)
        self.writer.anchors = {self.block.start: self.anchor}
        self.writer.story = SimpleNamespace(block_at=lambda offset: self.block)
        self.writer.document = SimpleNamespace(controller=SimpleNamespace(getViewCursor=lambda: self.view_cursor))

    def test_cursor_counts_unicode_code_points(self):
        self.assertTrue(self.writer.move_to(self.block.start + 7, lambda: True))
        self.cursor.goRight.assert_called_once_with(7, False)
        self.view_cursor.gotoRange.assert_called_once_with(self.cursor, False)

    def test_cursor_does_not_move_past_the_end_of_the_block(self):
        self.assertTrue(self.writer.move_to(self.block.start + 200, lambda: True))
        self.cursor.goRight.assert_called_once_with(len(self.block.text), False)

    def test_cursor_stays_at_the_start_of_the_block(self):
        self.assertTrue(self.writer.move_to(self.block.start - 3, lambda: True))
        self.cursor.goRight.assert_not_called()
        self.view_cursor.gotoRange.assert_called_once_with(self.cursor, False)


if __name__ == "__main__":
    unittest.main()
