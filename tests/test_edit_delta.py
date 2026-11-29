"""Regression tests for speaking removed LibreOffice text."""

import importlib.util
from pathlib import Path
import unittest


PATH = Path(__file__).resolve().parents[1] / "addon/appModules/libreofficeEnchanced/editDelta.py"
SPEC = importlib.util.spec_from_file_location("editDelta", PATH)
editDelta = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(editDelta)


class RemovedTextTests(unittest.TestCase):
    def test_writer_forward_character_and_word(self):
        self.assertEqual(editDelta.removed_text("Alpha beta z", "lpha beta z"), "A")
        self.assertEqual(editDelta.removed_text("lpha beta z", "beta z"), "lpha ")

    def test_backward_character_and_word(self):
        self.assertEqual(editDelta.removed_text("alpha beta z", "alpha beta "), "z")
        self.assertEqual(editDelta.removed_text("alpha beta ", "alpha "), "beta ")

    def test_punctuation_whitespace_and_unicode(self):
        self.assertEqual(editDelta.removed_text("A, B", "A B"), ",")
        self.assertEqual(editDelta.removed_text("A B", "AB"), " ")
        self.assertEqual(editDelta.removed_text("A😀ąB", "AB"), "😀ą")
        self.assertEqual(editDelta.removed_text("ABC", ""), "ABC")

    def test_repeated_text_uses_a_valid_deletion(self):
        self.assertEqual(editDelta.removed_text("go go go", "go go"), " go")
        self.assertEqual(editDelta.removed_text("ababa", "aba"), "ba")

    def test_invalid_changes(self):
        changes = (
            ("alpha", "alpha"),
            ("alpha", "alphas"),
            ("beta", "zeta"),
            ("alpha beta", "X beta"),
            ("abcd", "ac"),
        )
        for before, after in changes:
            with self.subTest(before=before, after=after):
                self.assertIsNone(editDelta.removed_text(before, after))


if __name__ == "__main__":
    unittest.main()
