"""Read open Base tables using a separate cursor over the displayed result set."""

import keyboardHandler
import ui

from .localization import translate as _
from .office import OFFICE_ERRORS


class GridAccess:
    def __init__(self, office):
        self.office = office
        self.review = None

    def active(self, window):
        return self.review is not None and self.review[0] == window

    def position(self, focus):
        if self.active(focus.windowHandle):
            return self.review[1:]
        return focus.rowNumber, focus.columnNumber

    def _read_row(self, row):
        if row < 1:
            raise IndexError
        browser = self.office.component()
        for grid in browser.getControls():
            try:
                rows = grid.getPeer().getRowSet()
            except OFFICE_ERRORS:
                continue
            if rows:
                result = rows.createResultSet()
                try:
                    if not result.absolute(row):
                        raise IndexError
                    metadata = result.getMetaData()
                    return [
                        (metadata.getColumnLabel(column), result.getString(column))
                        for column in range(1, metadata.getColumnCount() + 1)
                    ]
                finally:
                    result.dispose()
        raise LookupError("No result set for the displayed Base grid")

    def _speak(self, cells, row, column):
        label, value = cells[column - 1]
        position = _("Row {row}, column {column}").format(row=row, column=column)
        ui.message(", ".join([position, label, value or _("blank")]))

    def toggle(self, focus):
        if self.active(focus.windowHandle):
            self.review = None
            ui.message(_("Focus mode"))
            return
        row, column = self.position(focus)
        cells = self._read_row(row)
        if not 1 <= column <= len(cells):
            raise LookupError("The focused column is outside the result set")
        self.review = (focus.windowHandle, row, column)
        ui.message(_("Browse mode"))
        self._speak(cells, row, column)

    def move(self, focus, column_change, row_change, direction):
        if not self.active(focus.windowHandle):
            keyboardHandler.KeyboardInputGesture.fromName(direction).send()
            return
        row, column = self.position(focus)
        row += row_change
        column += column_change
        try:
            cells = self._read_row(row)
            if not 1 <= column <= len(cells):
                raise IndexError
        except IndexError:
            ui.message(_("Edge of table"))
            return
        self.review = (focus.windowHandle, row, column)
        self._speak(cells, row, column)

    def read_row(self, focus):
        row, _column = self.position(focus)
        cells = self._read_row(row)
        text = "\n".join(f"{label}, {value or _('blank')}" for label, value in cells)
        ui.browseableMessage(text, title=_("Table row {row}").format(row=row))

