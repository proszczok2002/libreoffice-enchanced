"""Exercise selection across Writer's accessible paragraphs without NVDA."""

import ast
from pathlib import Path
from types import SimpleNamespace
import unittest


SOURCE = Path(__file__).resolve().parents[1] / "addon/appModules/libreofficeEnchanced/editFeedback.py"
FUNCTIONS = {
    "selected_text",
    "count_selected_characters",
    "accessible_selection_count",
    "compound_text_editor",
    "_full_selection_count",
    "scan_writer_selection",
    "speak_selection_count",
}
Role = SimpleNamespace(PARAGRAPH=object(), HEADING=object(), SHAPE=object(), TEXTFRAME=object(), EDITABLETEXT=object())
POSITION_SELECTION = object()
POSITION_ALL = object()


def load_selection_helpers():
    parsed = ast.parse(SOURCE.read_text(encoding="utf-8"))
    parsed.body = [node for node in parsed.body if isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS]
    spoken = []
    namespace = {
        "_": lambda message: message,
        "Role": Role,
        "textInfos": SimpleNamespace(POSITION_SELECTION=POSITION_SELECTION, POSITION_ALL=POSITION_ALL),
        "ui": SimpleNamespace(message=spoken.append),
    }
    exec(compile(parsed, str(SOURCE), "exec"), namespace)
    return namespace, spoken


helpers, spoken = load_selection_helpers()
accessible_selection_count = helpers["accessible_selection_count"]
scan_writer_selection = helpers["scan_writer_selection"]
speak_selection_count = helpers["speak_selection_count"]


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
        characters = self.IAccessibleTextObject.nCharacters
        if position is POSITION_ALL:
            return SimpleNamespace(isCollapsed=not characters)
        if position is not POSITION_SELECTION:
            raise AssertionError("Expected the accessible selection")
        return SimpleNamespace(
            text=self.selection,
            isCollapsed=not self.selection,
            compareEndPoints=lambda whole, relation: (
                len(self.selection) - characters if relation == "endToEnd" else 0
            ),
        )


def connect(*paragraphs):
    for previous, following in zip(paragraphs, paragraphs[1:]):
        previous.flowsTo = following
        following.flowsFrom = previous


class AccessibleSelectionCountTests(unittest.TestCase):
    def test_counts_rendered_selection_with_normalized_line_breaks(self):
        info = SimpleNamespace(text="a\r\n\U0001f407", isCollapsed=False, compareEndPoints=lambda *_args: 0)
        editor = SimpleNamespace(role=Role.EDITABLETEXT, makeTextInfo=lambda _position: info)
        self.assertEqual(accessible_selection_count(editor), 3)

    def test_does_not_read_text_for_a_collapsed_selection(self):
        class CollapsedSelection:
            isCollapsed = True

            @property
            def text(self):
                raise AssertionError("Must not read a collapsed text selection")

        focus = SimpleNamespace(role=Role.EDITABLETEXT, makeTextInfo=lambda position: (
            CollapsedSelection() if position is POSITION_SELECTION else SimpleNamespace(isCollapsed=False)
        ))

        self.assertIsNone(accessible_selection_count(focus))
        empty = SimpleNamespace(role=Role.EDITABLETEXT, makeTextInfo=lambda _position: CollapsedSelection())
        self.assertEqual(accessible_selection_count(empty), 0)

    def test_previous_partial_selection_is_not_counted(self):
        class PartialSelection:
            isCollapsed = False

            def compareEndPoints(self, whole, relation):
                return -1 if relation == "endToEnd" else 0

            @property
            def text(self):
                raise AssertionError("Must wait until the editor selects the whole field")

        editor = SimpleNamespace(role=Role.EDITABLETEXT, makeTextInfo=lambda position: (
            PartialSelection() if position is POSITION_SELECTION else SimpleNamespace(isCollapsed=False)
        ))
        self.assertIsNone(accessible_selection_count(editor))


    def test_compound_field_counts_all_selected_paragraphs_and_line_breaks(self):
        shape = SimpleNamespace(role=Role.SHAPE)
        shape.children = []
        for text in ("Alpha beta first", "Second line z", "Third paragraph."):
            info = SimpleNamespace(text=text, isCollapsed=False, compareEndPoints=lambda *_args: 0)
            paragraph = SimpleNamespace(role=Role.PARAGRAPH, parent=shape, makeTextInfo=lambda _pos, info=info: info)
            shape.children.append(paragraph)

        self.assertEqual(accessible_selection_count(shape.children[-1]), 47)
        shape.role = Role.TEXTFRAME
        self.assertEqual(accessible_selection_count(shape.children[-1]), 47)

        collapsed = SimpleNamespace(isCollapsed=True)
        whole = SimpleNamespace(isCollapsed=False)
        shape.children[1].makeTextInfo = lambda position: collapsed if position is POSITION_SELECTION else whole
        self.assertIsNone(accessible_selection_count(shape.children[-1]))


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

        self.assertEqual(self.scan(focus), 18)

    def test_counts_crlf_as_one_and_adds_paragraph_separator_for_any_length(self):
        focus = Paragraph("a" * 254 + "\r\n")
        following = Paragraph("b" * 255)
        connect(focus, following)

        self.assertEqual(self.scan(focus), 511)
        following.selection += "b"
        self.assertEqual(self.scan(focus), 512)

    def test_blank_lines_between_selected_paragraphs_count_but_stop_at_unselected_text(self):
        previous = Paragraph("Before")
        focus = Paragraph("Focus")
        following = Paragraph("After")
        connect(
            Paragraph("Outside"), Paragraph(characters=8),
            previous, Paragraph(), focus, Paragraph(), following,
            Paragraph(characters=7), Paragraph("Outside"),
        )

        self.assertEqual(self.scan(focus), 20)

    def test_empty_focus_between_full_paragraphs_counts_all_separators(self):
        focus = Paragraph()
        connect(Paragraph("Alpha"), Paragraph(), focus, Paragraph(), Paragraph("Beta"))

        self.assertEqual(self.scan(focus), 13)

    def test_empty_focus_requires_selection_on_both_sides(self):
        focus = Paragraph()
        connect(focus, Paragraph("After"))

        self.assertIsNone(self.scan(focus))

    def test_empty_focus_cannot_prove_selection_with_an_unknown_edge(self):
        focus = Paragraph()
        connect(Paragraph(), Paragraph("Before"), focus, Paragraph("After"))

        self.assertIsNone(self.scan(focus))

    def test_empty_focus_cannot_prove_selection_with_an_unselected_paragraph(self):
        focus = Paragraph()
        connect(Paragraph("Before"), focus, Paragraph("After"), Paragraph(characters=8))

        self.assertIsNone(self.scan(focus))

    def test_empty_focus_cannot_accept_a_partial_range(self):
        focus = Paragraph()
        connect(Paragraph("Before"), focus, Paragraph("After", characters=8))

        self.assertIsNone(self.scan(focus))

    def test_non_empty_focus_with_no_selection_returns_no_count(self):
        focus = Paragraph(characters=5)
        connect(Paragraph("Before"), focus, Paragraph("After"))

        self.assertIsNone(self.scan(focus))

    def test_no_estimate_if_only_first_of_linked_paragraphs_reports_selection(self):
        focus = Paragraph("Selected")
        connect(focus, Paragraph(characters=10), Paragraph("Outside"))

        self.assertIsNone(self.scan(focus))

    def test_counts_short_isolated_paragraph(self):
        self.assertEqual(self.scan(Paragraph("Short")), 5)

    def test_no_estimate_with_unconfirmed_trailing_empty_paragraph(self):
        focus = Paragraph("Focus")
        connect(focus, Paragraph("After"), Paragraph())

        self.assertIsNone(self.scan(focus))

    def test_no_estimate_when_related_paragraph_is_in_another_window(self):
        focus, following, other = Paragraph("Focus"), Paragraph("After"), Paragraph("Other")
        other.windowHandle = 2
        connect(focus, following, other)

        self.assertIsNone(self.scan(focus))

    def test_no_estimate_when_flow_loops_back_to_focus(self):
        focus, following = Paragraph("Focus"), Paragraph("After")
        connect(focus, following)
        following.flowsTo = focus

        self.assertIsNone(self.scan(focus))

    def test_announces_only_the_count_even_for_short_selection_or_zero(self):
        spoken.clear()
        speak_selection_count(5)
        speak_selection_count(0)

        self.assertEqual(spoken, ["5 characters selected", "0 characters selected"])


if __name__ == "__main__":
    unittest.main()
