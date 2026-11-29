"""Exercise selection across Writer's accessible paragraphs without NVDA."""

import ast
from collections import deque
from pathlib import Path
from types import SimpleNamespace
import unittest


SOURCE = Path(__file__).resolve().parents[1] / "addon/appModules/libreofficeEnchanced/editFeedback.py"
FUNCTIONS = {"selected_text", "selection_summary", "scan_writer_selection"}
POSITION_SELECTION = object()


def load_selection_scanner():
    parsed = ast.parse(SOURCE.read_text(encoding="utf-8"))
    parsed.body = [
        node
        for node in parsed.body
        if (isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS)
        or (
            isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "LONG_TEXT" for target in node.targets)
        )
    ]
    namespace = {
        "deque": deque,
        "textInfos": SimpleNamespace(POSITION_SELECTION=POSITION_SELECTION),
    }
    exec(compile(parsed, str(SOURCE), "exec"), namespace)
    return namespace["scan_writer_selection"]


scan_writer_selection = load_selection_scanner()


class Paragraph:
    windowHandle = 1
    states = frozenset()

    def __init__(self, selection="", *, characters=None):
        self.selection = selection
        self.IAccessibleTextObject = SimpleNamespace(
            nCharacters=len(selection) if characters is None else characters,
        )
        self.flowsFrom = None
        self.flowsTo = None

    def makeTextInfo(self, position):
        if position is not POSITION_SELECTION:
            raise AssertionError("Expected the accessible selection")
        return SimpleNamespace(text=self.selection, isCollapsed=not self.selection)


def connect(*paragraphs):
    for previous, following in zip(paragraphs, paragraphs[1:]):
        previous.flowsTo = following
        following.flowsFrom = previous


class WriterSelectionTests(unittest.TestCase):
    def scan(self, focus):
        steps = scan_writer_selection(focus)
        with self.assertRaises(StopIteration) as finished:
            while True:
                next(steps)
        return finished.exception.value

    def test_reads_previous_and_next_selected_paragraphs_without_state_selected(self):
        previous, focus, following = Paragraph("Earlier"), Paragraph("Here"), Paragraph("Later")
        connect(previous, focus, following)

        self.assertEqual(self.scan(focus), (18, "Earlier\nHere\nLater"))

    def test_long_cutoff_counts_crlf_as_one_and_adds_paragraph_separator(self):
        focus = Paragraph("a" * 254 + "\r\n")
        following = Paragraph("b" * 255)
        connect(focus, following)
        self.assertEqual(self.scan(focus), (511, "a" * 254 + "\n\n" + "b" * 255))

        following.selection += "b"
        self.assertEqual(self.scan(focus), (512, ""))

    def test_blank_lines_between_selected_paragraphs_count_but_stop_at_unselected_text(self):
        previous = Paragraph("Before")
        focus = Paragraph("Focus")
        following = Paragraph("After")
        connect(
            Paragraph("Outside"), Paragraph(characters=8), Paragraph(),
            previous, Paragraph(), focus, Paragraph(), following,
            Paragraph(), Paragraph(characters=7), Paragraph("Outside"),
        )

        self.assertEqual(self.scan(focus), (20, "Before\n\nFocus\n\nAfter"))

    def test_no_estimate_if_only_first_paragraph_is_selected(self):
        focus = Paragraph("Selected")
        connect(focus, Paragraph(), Paragraph(characters=10), Paragraph("Outside"))

        self.assertIsNone(self.scan(focus))


if __name__ == "__main__":
    unittest.main()
