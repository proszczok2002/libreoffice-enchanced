"""Exercise Writer's selected ranges without NVDA or a UNO runtime."""

import ast
from pathlib import Path
from types import SimpleNamespace
import unittest

from test_edit_feedback import helpers


SOURCE = Path(__file__).resolve().parents[1] / "addon/appModules/libreofficeEnchanced/writerSelection.py"
module = ast.parse(SOURCE.read_text(encoding="utf-8"))
module.body = [node for node in module.body if not isinstance(node, ast.ImportFrom)]
namespace = {"count_selected_characters": helpers["count_selected_characters"]}
exec(compile(module, str(SOURCE), "exec"), namespace)
count_writer_selection = namespace["count_writer_selection"]
STRUCTURAL_SELECTION = namespace["STRUCTURAL_SELECTION"]


class Range:
    def __init__(self, value, *, start=0, end=0):
        self.value = value
        self.start = start
        self.end = end

    def getString(self):
        return self.value

    def getStart(self):
        return self.start

    def getEnd(self):
        return self.end

    def getText(self):
        return SimpleNamespace(compareRegionStarts=lambda first, second: second - first)


class Proxy:
    """Model the private bridge, which offers a callable for any public method name."""

    def __init__(self, **methods):
        self.methods = methods

    def __getattr__(self, name):
        def invoke(*args):
            self.assert_known(name)
            return self.methods[name](*args)
        return invoke

    def assert_known(self, name):
        if name not in self.methods:
            raise AssertionError("Unexpected UNO method: " + name)


def controller_with_ranges(*ranges, view_text=None):
    selection = Proxy(
        getSupportedServiceNames=lambda: ("com.sun.star.text.TextRanges",),
        getCount=lambda: len(ranges),
        getByIndex=ranges.__getitem__,
    )
    methods = {"getSelection": lambda: selection}
    if view_text is not None:
        methods["getViewCursor"] = lambda: Proxy(getString=lambda: view_text)
    return Proxy(**methods)


class WriterSelectionTests(unittest.TestCase):
    def test_retains_the_layout_aware_count_for_a_single_range(self):
        controller = controller_with_ranges(Range("unexpanded field"), view_text="a\r\n🐇")
        self.assertEqual(count_writer_selection(controller), 3)

    def test_reads_selected_text_in_one_cell_if_the_view_cursor_returns_empty(self):
        controller = controller_with_ranges(Range("inside the cell"), view_text="")
        self.assertEqual(count_writer_selection(controller), 15)

    def test_counts_each_range_without_inserting_a_separator(self):
        controller = controller_with_ranges(Range("a\r\nb"), Range("🐇"), Range(""))
        self.assertEqual(count_writer_selection(controller), 4)

    def test_reports_zero_for_a_confirmed_collapsed_range(self):
        controller = controller_with_ranges(Range("", start=8, end=8), view_text="")
        self.assertEqual(count_writer_selection(controller), 0)

    def test_returns_no_count_for_an_empty_range_that_spans_document_content(self):
        controller = controller_with_ranges(Range("", start=8, end=9), view_text="")
        self.assertIsNone(count_writer_selection(controller))

    def test_returns_no_partial_count_when_one_of_several_ranges_is_missing(self):
        controller = controller_with_ranges(Range("first range"), None)
        self.assertIsNone(count_writer_selection(controller))

    def test_returns_no_partial_count_when_a_range_has_no_exposed_text(self):
        controller = controller_with_ranges(Range("first range"), Range(None))
        self.assertIsNone(count_writer_selection(controller))

    def test_returns_no_count_when_no_range_is_available(self):
        self.assertIsNone(count_writer_selection(controller_with_ranges()))
        self.assertIsNone(count_writer_selection(Proxy(getSelection=lambda: None)))

    def test_recognizes_table_cursors_and_selected_document_objects(self):
        for service in ("TextTableCursor", "TextFrame", "TextGraphicObject", "TextEmbeddedObject"):
            with self.subTest(service=service):
                selection = Proxy(getSupportedServiceNames=lambda: ("com.sun.star.text." + service,))
                controller = Proxy(getSelection=lambda: selection)
                self.assertIs(count_writer_selection(controller), STRUCTURAL_SELECTION)

    def test_leaves_an_ambiguous_shape_collection_to_the_focused_accessible_editor(self):
        selection = Proxy(getSupportedServiceNames=lambda: ("com.sun.star.drawing.ShapeCollection",))
        self.assertIsNone(count_writer_selection(Proxy(getSelection=lambda: selection)))
