"""Use confirmed LibreOffice text edits to announce what changed."""

from controlTypes import Role, State
import speech
import textInfos
import ui
from appModules.soffice import SymphonyDocument

from .editDelta import removed_text
from .localization import translate as _
from .office import OFFICE_ERRORS


EDITOR_ROLES = frozenset((Role.EDITABLETEXT, Role.PARAGRAPH, Role.HEADING))
EDIT_ERRORS = (RuntimeError, NotImplementedError, *OFFICE_ERRORS)
LONG_TEXT = 512
MAX_EDIT_TEXT = 65536


class TextSelectionFeedback:
    """Hold native text announcements while the add-on counts Ctrl+A."""

    def detectPossibleSelectionChange(self):
        if self.appModule.text_selection_pending(self.windowHandle, include_reported=True):
            initialize = getattr(self, "initAutoSelectDetection", None)
            if initialize is not None:
                initialize()
            return
        handler = getattr(super(), "detectPossibleSelectionChange", None)
        if handler is not None:
            handler()

    def event_stateChange(self):
        if self.appModule.text_selection_pending(self.windowHandle, include_reported=True) and State.SELECTED in self.states:
            return
        super().event_stateChange()

    def _suppress_selection_focus(self):
        pending = self.appModule.text_selection_pending
        window = self.windowHandle
        return pending(window) or (
            pending(window, include_reported=True) and State.SELECTED in self.states
        )

    def reportFocus(self):
        if not self._suppress_selection_focus():
            super().reportFocus()


class TextSelectionDocument(SymphonyDocument):
    """Suppress native compound-document selection speech during Ctrl+A."""

    def detectPossibleSelectionChange(self):
        root = self.rootNVDAObject
        if root.appModule.text_selection_pending(root.windowHandle, include_reported=True):
            self.initAutoSelectDetection()
        else:
            super().detectPossibleSelectionChange()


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


def count_selected_characters(text):
    return len(text) - text.count("\r\n")


def accessible_selection_count(focus):
    """Count the text editor's complete range, including paragraphs in compound text fields."""
    paragraphs = (focus,)
    parent = compound_text_editor(focus)
    if parent is not None:
        children = tuple(child for child in parent.children if child.role in (Role.PARAGRAPH, Role.HEADING))
        if focus in children:
            paragraphs = children
    count = len(paragraphs) - 1
    for paragraph in paragraphs:
        length = _full_selection_count(paragraph)
        if length is None:
            return None
        count += length
    return count


def compound_text_editor(focus):
    if focus.role in (Role.PARAGRAPH, Role.HEADING):
        parent = getattr(focus, "parent", None)
        if parent is not None and parent.role in (Role.SHAPE, Role.TEXTFRAME):
            return parent
    return None


def _full_selection_count(focus):
    info = focus.makeTextInfo(textInfos.POSITION_SELECTION)
    whole = focus.makeTextInfo(textInfos.POSITION_ALL)
    if info.isCollapsed:
        return 0 if whole.isCollapsed else None
    if info.compareEndPoints(whole, "startToStart") or info.compareEndPoints(whole, "endToEnd"):
        return None
    return count_selected_characters(info.text)


def scan_writer_selection(focus):
    """Count a complete selection across Writer's accessible paragraphs."""
    count = count_selected_characters(selected_text(focus))
    empty_anchor = not count
    if empty_anchor and focus.IAccessibleTextObject.nCharacters != 0:
        return None
    linked = False
    selected_directions = 0
    for direction in ("flowsFrom", "flowsTo"):
        paragraph = focus
        empty = 0
        before = count
        while True:
            adjacent = getattr(paragraph, direction)
            if adjacent is None:
                if empty:
                    return None
                break
            linked = True
            if adjacent == paragraph or adjacent == focus or adjacent.windowHandle != focus.windowHandle:
                return None
            paragraph = adjacent
            yield
            length = (
                _full_selection_count(paragraph)
                if empty_anchor else count_selected_characters(selected_text(paragraph))
            )
            if not length:
                if paragraph.IAccessibleTextObject.nCharacters == 0:
                    empty += 1
                    continue
                if empty or empty_anchor:
                    return None
                break
            count += length + empty + 1
            empty = 0
        if count > before:
            selected_directions += 1
    if empty_anchor:
        # A blank gives us no selection range. Only include its separators
        # when full text selections bracket it and both ends of the flow
        # were reached without a gap.
        return count if selected_directions == 2 else None
    # An isolated paragraph exposes the entire range. In a linked flow, one
    # visible selection on its own cannot distinguish a partial IA2 result.
    return count if not linked or selected_directions else None


def speak_selection_count(count):
    ui.message(_("{count} characters selected").format(count=count))
