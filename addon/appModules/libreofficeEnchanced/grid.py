"""Read open Base tables using a separate cursor over the displayed result set."""

from .localization import translate as _
from .office import OFFICE_ERRORS


class GridAccess:
    def __init__(self):
        self.review = None

    def active(self, window):
        review = self.review
        return review is not None and review[0] == window

    def position(self, window, row, column):
        if self.active(window):
            return self.review[1:]
        return row, column

    @staticmethod
    def _read_row(office, row):
        if row < 1:
            raise IndexError
        browser = office.component()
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

    @staticmethod
    def _cell_message(cells, row, column):
        label, value = cells[column - 1]
        position = _("Row {row}, column {column}").format(row=row, column=column)
        return ", ".join([position, label, value or _("blank")])

    def toggle(self, office, window, row, column):
        if self.active(window):
            self.review = None
            return (_("Focus mode"),)
        cells = self._read_row(office, row)
        if not 1 <= column <= len(cells):
            raise LookupError("The focused column is outside the result set")
        self.review = (window, row, column)
        return _("Browse mode"), self._cell_message(cells, row, column)

    def move(self, office, window, column_change, row_change):
        if not self.active(window):
            return None
        row, column = self.review[1:]
        row += row_change
        column += column_change
        try:
            cells = self._read_row(office, row)
            if not 1 <= column <= len(cells):
                raise IndexError
        except IndexError:
            return _("Edge of table")
        self.review = (window, row, column)
        return self._cell_message(cells, row, column)

    def read_row(self, office, window, row, column):
        row, _column = self.position(window, row, column)
        cells = self._read_row(office, row)
        text = "\n".join(f"{label}, {value or _('blank')}" for label, value in cells)
        return _("Table row {row}").format(row=row), text
