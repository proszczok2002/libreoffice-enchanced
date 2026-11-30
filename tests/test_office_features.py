"""Check non-Writer feature behavior against deterministic UNO responses."""

import ast
from html import escape
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from test_office_worker import SOURCE_DIRECTORY


def load_office_code(file_name):
    path = SOURCE_DIRECTORY / file_name
    tree = ast.parse(path.read_text(encoding="utf-8"))
    tree.body = [node for node in tree.body if not isinstance(node, (ast.Import, ast.ImportFrom))]
    values = {
        "_": lambda text: text,
        "Entry": lambda label, move: SimpleNamespace(label=label, move=move),
        "log": Mock(),
        "escape": escape,
        "indexed": iter,
        "enumerate_uno": iter,
        "property_value": lambda obj, name, default=None: getattr(obj, name, default),
        "OFFICE_ERRORS": (AttributeError, LookupError, ValueError),
    }
    exec(compile(tree, str(path), "exec"), values)
    return SimpleNamespace(**values)


calc = load_office_code("calc.py")
draw = load_office_code("draw.py")
base = load_office_code("grid.py")


def cell(column, row, value):
    return SimpleNamespace(
        getString=lambda: value,
        getCellAddress=lambda: SimpleNamespace(Column=column, Row=row),
        getAnnotation=lambda: SimpleNamespace(getString=lambda: f"Note at {column},{row}"),
    )


class CalcFeaturesTests(unittest.TestCase):
    def setUp(self):
        values = [["", "Amount"], ["January", "12"], ["February", ""]]
        self.cells = {(col, row): cell(col, row, value)
                      for row, cells in enumerate(values) for col, value in enumerate(cells)}
        self.sheet = SimpleNamespace(
            getName=lambda: "Sales",
            getCellByPosition=lambda col, row: self.cells[col, row],
            getColumns=lambda: SimpleNamespace(getCount=lambda: 2),
            getRows=lambda: SimpleNamespace(getCount=lambda: 3),
        )
        self.model = SimpleNamespace(
            getURL=lambda: "file:///test/sales.ods",
            getCurrentSelection=Mock(return_value=self.cells[1, 1]),
        )
        self.controller = SimpleNamespace(getActiveSheet=lambda: self.sheet, select=Mock(return_value=True))
        self.document = SimpleNamespace(model=self.model, controller=self.controller)
        self.calc = calc.CalcAccess()

    def test_review_uses_headers_active_position_note_and_restores_selected_cell(self):
        self.model.getCurrentSelection.return_value = self.cells[0, 0]
        self.assertEqual(self.calc.set_header(self.document, 10, "column", False), "Column headers start at A1.")
        self.assertEqual(self.calc.set_header(self.document, 10, "row", False), "Row headers start at A1.")
        self.model.getCurrentSelection.return_value = self.cells[1, 1]
        self.assertEqual(self.calc.toggle_review(self.document, 10), ("Browse mode", "B2, Amount, January, 12"))
        self.assertEqual(self.calc.move(self.document, 10, 0, 1), "B3, Amount, February, blank")
        self.assertEqual(self.calc.move(self.document, 10, 0, 1), "Edge of sheet")
        self.assertEqual(self.calc.note(self.document, 10), "Note at 1,2")
        self.assertEqual(self.calc.toggle_review(self.document, 10), ("Focus mode",))
        self.controller.select.assert_called_once_with(self.cells[1, 2])

    def test_header_preference_is_kept_per_window_and_can_be_cleared(self):
        self.model.getCurrentSelection.return_value = self.cells[1, 0]
        self.calc.set_header(self.document, 10, "column", False)
        self.model.getCurrentSelection.return_value = self.cells[1, 1]

        self.assertEqual(self.calc.header_message(self.document, 10), "Amount")
        self.assertIsNone(self.calc.header_message(self.document, 20))
        self.assertEqual(self.calc.set_header(self.document, 10, "column", True), "Column headers cleared.")
        self.assertEqual(self.calc.header_message(self.document, 10), "")
        self.assertEqual(calc.address(16383, 1048575), "XFD1048576")


def shape(content="", kind="TextShape", **properties):
    return SimpleNamespace(getString=lambda: content, getShapeType=lambda: f"com.sun.star.drawing.{kind}", **properties)


class DrawingFeaturesTests(unittest.TestCase):
    def test_reading_escapes_text_and_preserves_page_links_and_table_cells(self):
        class Group(list):
            def getShapeType(self):
                return "com.sun.star.drawing.GroupShape"

        class Page(list):
            def __init__(self, name, shapes=()):
                super().__init__(shapes)
                self.getName = lambda: name

        model = SimpleNamespace(
            getRows=lambda: SimpleNamespace(getCount=lambda: 1),
            getColumns=lambda: SimpleNamespace(getCount=lambda: 2),
            getCellByPosition=lambda col, _row: SimpleNamespace(getString=lambda: ("Name", "<2>")[col]),
        )
        first = Page("A & B", [Group([shape("<Hello>", Description="Useful & helpful")])])
        second = Page("Table", [shape(kind="TableShape", Model=model, Title="Results")])
        document = SimpleNamespace(kind="draw", model=SimpleNamespace(getDrawPages=lambda: [first, second]))

        title, preview = draw.read_pages(document)

        self.assertEqual(title, "Drawing")
        self.assertIn('<a href="#page-2">Table</a>', preview)
        self.assertIn('<h2 id="page-1">A &amp; B</h2>', preview)
        self.assertIn("<p>&lt;Hello&gt;</p><p>Useful &amp; helpful</p>", preview)
        self.assertIn("<table><caption>Results</caption><tr><td>Name</td><td>&lt;2&gt;</td></tr></table>", preview)

    def test_slide_reader_deduplicates_content_and_switches_to_notes(self):
        class Slide(list):
            def getName(self):
                return "First"

            def getNotesPage(self):
                return [shape("ignore", "FooterShape"), shape("Read this note")]

        slide = Slide([shape("Heading"), shape(Description="Diagram description")])
        show = SimpleNamespace(getCurrentSlide=lambda: slide, getCurrentSlideIndex=lambda: 0)
        mode = SimpleNamespace(isRunning=Mock(return_value=True), getController=lambda: show)
        model = SimpleNamespace(getURL=lambda: "file:///talk.odp", getPresentation=lambda: mode)
        document = SimpleNamespace(kind="impress", model=model)
        reader = draw.SlideSpeech()

        self.assertEqual(reader.read(document), "Slide 1, First\nHeading\nDiagram description")
        self.assertIsNone(reader.read(document))
        self.assertEqual(reader.toggle(document), ("Speaker notes", "Read this note"))
        mode.isRunning.return_value = False
        self.assertIsNone(reader.read(document))
        self.assertFalse(reader.notes)


class BaseFeaturesTests(unittest.TestCase):
    def setUp(self):
        data = (("Ada", ""), ("Bob", "Berlin"))
        self.cursor = Mock()
        self.cursor.absolute.side_effect = lambda row: 1 <= row <= len(data)
        self.cursor.getMetaData.return_value = SimpleNamespace(
            getColumnCount=lambda: 2, getColumnLabel=lambda col: ("Name", "City")[col - 1],
        )
        current_row = lambda: self.cursor.absolute.call_args[0][0]
        self.cursor.getString.side_effect = lambda col: data[current_row() - 1][col - 1]
        grid = SimpleNamespace(getPeer=lambda: SimpleNamespace(
            getRowSet=lambda: SimpleNamespace(createResultSet=lambda: self.cursor),
        ))
        self.office = SimpleNamespace(component=lambda: SimpleNamespace(getControls=lambda: [grid]))
        self.base = base.GridAccess()

    def test_review_reports_coordinates_blank_values_and_current_row(self):
        self.assertEqual(self.base.toggle(self.office, 12, 1, 1), ("Browse mode", "Row 1, column 1, Name, Ada"))
        self.assertEqual(self.base.move(self.office, 12, 1, 0), "Row 1, column 2, City, blank")
        self.assertEqual(self.base.move(self.office, 12, 0, 1), "Row 2, column 2, City, Berlin")
        self.assertEqual(self.base.move(self.office, 12, 0, 1), "Edge of table")
        self.assertEqual(self.base.read_row(self.office, 12, 1, 1), ("Table row 2", "Name, Bob\nCity, Berlin"))
        self.assertEqual(self.cursor.dispose.call_count, 5)
        self.assertEqual(self.base.toggle(self.office, 12, 2, 2), ("Focus mode",))

    def test_releases_the_independent_cursor_even_if_metadata_read_fails(self):
        self.cursor.getMetaData.side_effect = ValueError("Bad metadata")
        with self.assertRaises(ValueError):
            self.base.toggle(self.office, 12, 1, 1)
        self.cursor.dispose.assert_called_once_with()
        self.assertFalse(self.base.active(12))
