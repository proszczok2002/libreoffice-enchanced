"""Use confirmed LibreOffice text edits to announce what changed."""

from collections import deque

from controlTypes import Role, State
import speech
import textInfos
import ui

from .editDelta import removed_text
from .localization import translate as _
from .office import OFFICE_ERRORS


EDITOR_ROLES = frozenset((Role.EDITABLETEXT, Role.PARAGRAPH, Role.HEADING))
EDIT_ERRORS = (RuntimeError, NotImplementedError, *OFFICE_ERRORS)
LONG_TEXT = 512
MAX_EDIT_TEXT = 65536


def is_editor(focus):
    if focus.role not in EDITOR_ROLES:
        return False
    states = focus.states
    return State.EDITABLE in states and State.READONLY not in states and State.PROTECTED not in states


def selected_text(focus):
    info = focus.makeTextInfo(textInfos.POSITION_SELECTION)
    return info.text if not info.isCollapsed else ""


def can_capture_deletion(focus, backward):
    try:
        accessible = focus.IAccessibleTextObject
        count = accessible.nCharacters
        caret = accessible.caretOffset
    except EDIT_ERRORS:
        return True
    if count > MAX_EDIT_TEXT:
        return False
    at_boundary = caret == (0 if backward else count)
    return not at_boundary or not focus.makeTextInfo(textInfos.POSITION_SELECTION).isCollapsed


def confirmed_deletion(focus, before, after):
    count = len(before) - len(after)
    if count <= 0:
        return None
    try:
        wide_offset = focus.IAccessibleTextObject.caretOffset
        if wide_offset >= 0:
            # IA2 offsets count UTF-16 units, unlike Python string offsets.
            caret = len(after.encode("utf-16-le")[:wide_offset * 2].decode("utf-16-le"))
            if before[:caret] == after[:caret] and before[caret + count:] == after[caret:]:
                return before[caret:caret + count]
    except EDIT_ERRORS:
        pass
    return removed_text(before, after)


def speak_deleted(text):
    if len(text) >= LONG_TEXT:
        ui.message(_("{count} characters deleted").format(count=len(text)))
    elif len(text) == 1 or text.isspace():
        speech.speakSpelling(text)
    else:
        ui.message(text.strip())


def selection_summary(text):
    text = text.replace("\r\n", "\n")
    count = len(text)
    return count, text if count < LONG_TEXT else ""


def scan_writer_selection(focus):
    """Read contiguous selected text across Writer's accessible paragraphs."""
    count, first = selection_summary(selected_text(focus))
    if not count:
        return None
    parts = deque([first])
    crossed_paragraph = False
    for direction in ("flowsFrom", "flowsTo"):
        paragraph = focus
        empty = 0
        while True:
            adjacent = getattr(paragraph, direction)
            if adjacent is None or adjacent == paragraph or adjacent == focus:
                break
            if adjacent.windowHandle != focus.windowHandle:
                break
            paragraph = adjacent
            yield
            length, piece = selection_summary(selected_text(paragraph))
            if not length:
                if paragraph.IAccessibleTextObject.nCharacters == 0:
                    empty += 1
                    continue
                break
            crossed_paragraph = True
            breaks = empty + 1
            empty = 0
            count += length + breaks
            if count < LONG_TEXT:
                if direction == "flowsFrom":
                    parts.appendleft(piece + "\n" * breaks)
                else:
                    parts.append("\n" * breaks + piece)
            elif parts:
                parts.clear()
    return (count, "".join(parts)) if crossed_paragraph else None


def speak_selection(summary):
    count, text = summary
    if text:
        speech.speakTextSelected(text)
    elif count:
        ui.message(_("{count} characters selected").format(count=count))
