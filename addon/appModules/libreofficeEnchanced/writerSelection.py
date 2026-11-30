"""Count the text represented by Writer's current UNO selection."""

from .editFeedback import count_selected_characters


STRUCTURAL_SELECTION = object()
_TEXT_RANGES = "com.sun.star.text.TextRanges"
_STRUCTURAL_SERVICES = frozenset((
    "com.sun.star.text.TextTableCursor",
    "com.sun.star.text.TextFrame",
    "com.sun.star.text.TextGraphicObject",
    "com.sun.star.text.TextEmbeddedObject",
))


def count_writer_selection(controller):
    """Return a character count, an explicit structural selection, or None if unknown."""
    selection = controller.getSelection()
    if selection is None:
        return None
    services = selection.getSupportedServiceNames()
    if _TEXT_RANGES not in services:
        if _STRUCTURAL_SERVICES.intersection(services):
            return STRUCTURAL_SELECTION
        # Writer returns a shape collection even when editing the text inside a shape.
        # Let the accessibility provider establish whether a text editor has the focus.
        return None

    size = selection.getCount()
    if size < 1:
        return None
    if size == 1:
        # The live cursor uses the document's layout when expanding Writer fields.
        # In a table cell, Writer may only expose selected text via the indexed range.
        value = controller.getViewCursor().getString()
        if isinstance(value, str) and value:
            return count_selected_characters(value)

    count = 0
    for index in range(size):
        text_range = selection.getByIndex(index)
        if text_range is None:
            return None
        value = text_range.getString()
        if not isinstance(value, str):
            return None
        if not value:
            text = text_range.getText()
            start = text_range.getStart()
            end = text_range.getEnd()
            if text is None or start is None or end is None or text.compareRegionStarts(start, end):
                return None
        count += count_selected_characters(value)
    return count
