"""Cell reading, headers and the Elements List for Calc."""

import ui
from logHandler import log

from .elements import Entry, show_elements
from .localization import translate as _
from .office import OFFICE_ERRORS, enumerate_uno, indexed, property_value


ANNOTATION = 8
FORMULA = 16


def column_name(column):
    name = ""
    value = column + 1
    while value > 0:
        value, remainder = divmod(value - 1, 26)
        name = chr(ord("A") + remainder) + name
    return name


def address(column, row):
    return f"{column_name(column)}{row + 1}"


def selected_coordinates(document):
    selection = document.model.getCurrentSelection()
    try:
        cell = selection.getCellAddress()
        return cell.Column, cell.Row
    except OFFICE_ERRORS:
        selected_range = selection.getRangeAddress()
        return selected_range.StartColumn, selected_range.StartRow


class CalcAccess:
    def __init__(self):
        self.headers = {}
        self.review = None

    def _context(self, document, window):
        sheet = document.controller.getActiveSheet()
        key = (window, document.model.getURL(), sheet.getName())
        return sheet, key

    def active_review(self, window):
        return self.review is not None and self.review[0][0] == window

    def _cell(self, sheet, column, row):
        return sheet.getCellByPosition(column, row)

    def _header_labels(self, sheet, key, col, row):
        headers = self.headers.get(key, {})
        labels = []
        column = headers.get("column")
        if column is not None and col >= column[0] and row > column[1]:
            labels.append(self._cell(sheet, col, column[1]).getString().strip())
        row_header = headers.get("row")
        if row_header is not None and col > row_header[0] and row >= row_header[1]:
            labels.append(self._cell(sheet, row_header[0], row).getString().strip())
        return [label for label in labels if label]

    def announce(self, sheet, key, col, row):
        cell = self._cell(sheet, col, row)
        text = cell.getString().strip() or _("blank")
        ui.message(", ".join([address(col, row), *self._header_labels(sheet, key, col, row), text]))

    def toggle_review(self, document, window):
        sheet, key = self._context(document, window)
        if self.review and self.review[0] == key:
            col, row = self.review[1:]
            self.review = None
            try:
                document.controller.select(self._cell(sheet, col, row))
            except OFFICE_ERRORS:
                log.debugWarning("Calc could not select the reviewed cell", exc_info=True)
        else:
            col, row = selected_coordinates(document)
            self.review = (key, col, row)
            self.announce(sheet, key, col, row)

    def move(self, document, window, col_change, row_change):
        sheet, key = self._context(document, window)
        if self.review and self.review[0] == key:
            col, row = self.review[1:]
            reviewing = True
        else:
            col, row = selected_coordinates(document)
            reviewing = False
        col += col_change
        row += row_change
        if not (0 <= col < sheet.getColumns().getCount() and 0 <= row < sheet.getRows().getCount()):
            ui.message(_("Edge of sheet"))
            return
        if reviewing:
            self.review = (key, col, row)
            self.announce(sheet, key, col, row)
        else:
            cell = self._cell(sheet, col, row)
            if not document.controller.select(cell):
                ui.message(_("Could not select the cell."))

    def set_header(self, document, window, axis, clear):
        _sheet, key = self._context(document, window)
        headers = self.headers.setdefault(key, {})
        if clear:
            headers.pop(axis, None)
            ui.message(_("Column headers cleared.") if axis == "column" else _("Row headers cleared."))
        else:
            col, row = selected_coordinates(document)
            headers[axis] = col, row
            template = _("Column headers start at {address}.") if axis == "column" else _("Row headers start at {address}.")
            ui.message(template.format(address=address(col, row)))

    def announce_headers(self, document, window):
        sheet, key = self._context(document, window)
        if key not in self.headers:
            return
        col, row = selected_coordinates(document)
        labels = self._header_labels(sheet, key, col, row)
        if labels:
            ui.message(", ".join(labels))

    def report_note(self, document, window, repeat):
        sheet, key = self._context(document, window)
        if self.review and self.review[0] == key:
            col, row = self.review[1:]
        else:
            col, row = selected_coordinates(document)
        note = self._cell(sheet, col, row).getAnnotation().getString().strip()
        if not note:
            ui.message(_("No note in this cell."))
        elif repeat:
            ui.browseableMessage(note, title=_("Cell note"))
        else:
            ui.message(note)

    def elements(self, document):
        controller = document.controller
        active = controller.getActiveSheet()

        def select(cell):
            self.review = None
            controller.select(cell)

        def select_sheet(sheet):
            self.review = None
            controller.setActiveSheet(sheet)

        def sheet_entries():
            for sheet in indexed(document.model.getSheets()):
                yield Entry(sheet.getName(), lambda sheet=sheet: select_sheet(sheet))

        def cell_entries(flag):
            ranges = active.queryContentCells(flag)
            cells = ranges.getCells()
            for cell in enumerate_uno(cells.createEnumeration()):
                position = cell.getCellAddress()
                label = cell.getAnnotation().getString() if flag == ANNOTATION else cell.getFormula()
                if label:
                    yield Entry(f"{address(position.Column, position.Row)}  {label}", lambda cell=cell: select(cell))

        def chart_entries():
            names = set(active.getCharts().getElementNames())
            for shape in indexed(active.getDrawPage()):
                name = property_value(shape, "PersistName", "")
                if name in names:
                    label = property_value(shape, "Title", "") or name
                    yield Entry(label, lambda shape=shape: select(shape))

        def controls_in(form):
            for model in indexed(form):
                if model.supportsService("com.sun.star.form.component.Form"):
                    yield from controls_in(model)
                    continue
                label = property_value(model, "Label", "") or property_value(model, "Name", "")
                if label:
                    yield Entry(label, lambda model=model: controller.getControl(model).getPeer().setFocus())

        def form_entries():
            for form in indexed(active.getDrawPage().getForms()):
                yield from controls_in(form)

        show_elements(_("Calc Elements List"), {
            _("&Sheets"): sheet_entries,
            _("&Formulas"): lambda: cell_entries(FORMULA),
            _("&Notes"): lambda: cell_entries(ANNOTATION),
            _("&Charts"): chart_entries,
            _("Form f&ields"): form_entries,
        })

