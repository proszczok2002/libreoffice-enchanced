"""Browse Writer's full document while leaving the edit caret under Writer's control."""

from collections import defaultdict
import re
from urllib.parse import unquote

import api
import braille
import browseMode
import config
import controlTypes
import core
import speech
import textInfos
import ui
import wx
from appModules.soffice import SymphonyDocument, SymphonyDocumentTextInfo, SymphonyText
from IAccessibleHandler import IA2
from logHandler import log
from speech import sayAll
from speech.speech import getPropertiesSpeech
from textInfos.offsets import Offsets
from scriptHandler import script

from .localization import translate as _
from .office import OFFICE_ERRORS, enumerate_uno, property_value
from .review import Story, StoryBrowseMode, StoryTextInfo


Role = controlTypes.Role
CELL_NAME = re.compile(r"([A-Za-z]+)([0-9]+)")



def control(role, **fields):
    return textInfos.ControlField(role=role, **fields)


class WriterElementsList(browseMode.ElementsListDialog):
    ELEMENT_TYPES = (
        ("link", _("&Links")),
        ("heading", _("&Headings")),
        ("table", _("&Tables")),
        ("annotation", _("&Annotations")),
    )

    def __init__(self, document):
        super().__init__(document)
        self.SetTitle(_("Elements List"))
        for child in self.GetChildren():
            if isinstance(child, wx.RadioBox):
                child.SetLabel(_("Type"))
                break
        label = self.filterEdit.GetPrevSibling()
        if isinstance(label, wx.StaticText):
            label.SetLabel(_("Filter &by"))
        self.activateButton.SetLabel(_("Activate"))
        self.moveButton.SetLabel(_("&Move to"))
        cancel = self.FindWindow(wx.ID_CANCEL)
        if cancel:
            cancel.SetLabel(_("Cancel"))
        self.Layout()


class WriterStory(Story):
    def __init__(self, document):
        super().__init__()
        self.document = document
        self.last_list_id = None
        self.read_text(document.model.getText())
        self.finish()

    def read_text(self, text, fields=()):
        for element in enumerate_uno(text.createEnumeration()):
            if element.supportsService("com.sun.star.text.Paragraph"):
                self.add_paragraph(element, fields)
            elif element.supportsService("com.sun.star.text.TextTable"):
                self.add_table(element, fields)

    def add_paragraph(self, paragraph, fields):
        level = int(property_value(paragraph, "OutlineLevel", 0) or 0)
        list_id = (property_value(paragraph, "ListId", "") or "") if not level else ""
        if level:
            fields = fields + (control(Role.HEADING, level=level),)
        if list_id:
            fields = fields + (control(Role.LIST, level=1), control(Role.LISTITEM))
        block = self.add(paragraph.getString(), paragraph, fields)
        if level:
            self.element("heading", block, level=level)
        if list_id:
            if list_id != self.last_list_id:
                self.element("list", block)
            self.element("listItem", block)
        self.last_list_id = list_id
        offset = 0
        for portion in enumerate_uno(paragraph.createEnumeration()):
            portion_type = property_value(portion, "TextPortionType", "")
            value = portion.getString()
            size = len(value)
            target = property_value(portion, "HyperLinkURL", "") if size else ""
            if target:
                prior = block.links[-1] if block.links else None
                if prior and prior.target == target and prior.end == block.start + offset:
                    prior.end += size
                    prior.label += value
                else:
                    self.element("link", block, label=value, target=target, start=offset, end=offset + size)
            elif portion_type == "Annotation":
                note = property_value(portion, "TextField")
                comment = property_value(note, "Content", "") if note else ""
                if comment:
                    self.element("annotation", block, label=comment, start=offset, end=offset)
            offset += size
        return block

    def add_table(self, table, outer_fields):
        rows = table.getRows()
        height = rows.getCount()
        named_cells = defaultdict(list)
        for name in table.getCellNames():
            match = CELL_NAME.match(name)
            if not match:
                continue
            column = 0
            for letter in match[1].upper():
                column = 26 * column + ord(letter) - ord("A") + 1
            named_cells[int(match[2])].append((column, name))
        row_separators = {}
        for row_number in named_cells:
            if row_number > height:
                continue
            row_separators[row_number] = property_value(rows.getByIndex(row_number - 1), "TableColumnSeparators", ()) or ()
        positions = sorted({separator.Position for values in row_separators.values() for separator in values})
        columns_at = {position: column for column, position in enumerate(positions, 2)}
        width = len(positions) + 1
        width = max(width, max((col for cells in named_cells.values() for col, _ in cells), default=1))
        table_id = len(self.tables) + 1
        self.tables[table_id] = cells = {}
        table_field = control(Role.TABLE, **{"table-id": table_id, "table-rowcount": height, "table-columncount": width})
        first = None
        headers = {}
        header_rows = int(property_value(table, "HeaderRowCount", 0) or 0) if property_value(table, "RepeatHeadline", False) else 0
        for row in sorted(named_cells):
            row_cells = sorted(named_cells[row])
            separators = row_separators.get(row, ())
            boundaries = [1, *(columns_at[s.Position] for s in separators if s.IsVisible), width + 1]
            use_boundaries = len(boundaries) == len(row_cells) + 1
            for index, (named_column, name) in enumerate(row_cells):
                cell = table.getCellByName(name)
                row_span = int(property_value(cell, "RowSpan", 1) or 1)
                if row_span < 1:
                    continue
                column = boundaries[index] if use_boundaries else named_column
                col_span = boundaries[index + 1] - column if use_boundaries else 1
                cell_field = control(
                    Role.TABLECOLUMNHEADER if row <= header_rows else Role.TABLECELL,
                    **{
                        "table-id": table_id,
                        "table-rownumber": row,
                        "table-columnnumber": column,
                        "table-rowsspanned": row_span,
                        "table-columnsspanned": col_span,
                        "table-columnheadertext": headers.get(column, ""),
                    },
                )
                fields = outer_fields + (table_field, cell_field)
                start_index = len(self.blocks)
                self.read_text(cell.getText(), fields)
                if len(self.blocks) == start_index:
                    self.add("", cell.getStart(), fields)
                first_block = self.blocks[start_index]
                if first is None:
                    first = first_block
                for r in range(row, row + row_span):
                    for c in range(column, column + col_span):
                        cells[r, c] = (first_block.start, self.blocks[-1].end + 1)
                        if row <= header_rows:
                            headers[c] = cell.getString()
        if first is not None:
            self.element("table", first, label=table.getName())

    def move_to(self, offset):
        block = self.block_at(offset)
        if block.anchor is None:
            return
        prefix = block.text[:max(0, offset - block.start)]
        count = len(prefix.encode("utf-16-le", errors="surrogatepass")) // 2
        cursor = block.anchor.getText().createTextCursorByRange(block.anchor.getStart())
        while count:
            length = min(count, 32767)
            if not cursor.goRight(length, False):
                break
            count -= length
        self.document.controller.getViewCursor().gotoRange(cursor, False)

    def offset_of_range(self, position):
        start = position.getStart()
        for block in self.blocks:
            if block.anchor is None:
                continue
            anchor = block.anchor
            try:
                text = anchor.getText()
                if text.compareRegionStarts(anchor.getStart(), start) < 0:
                    continue
                if text.compareRegionStarts(anchor.getEnd(), start) > 0:
                    continue
                selection = text.createTextCursorByRange(anchor.getStart())
                selection.gotoRange(start, True)
                return block.start + min(len(selection.getString()), len(block.text))
            except OFFICE_ERRORS:
                continue
        return None

    def view_offset(self):
        return self.offset_of_range(self.document.controller.getViewCursor())


class WriterEditingText(SymphonyText):
    """Speak a line when the edit caret moves to a different text object."""

    def _edit_speech_owner(self):
        root = getattr(self.appModule, "writer_root", None)
        if root is not None and root.windowHandle == self.windowHandle:
            return root
        return self

    # NVDA normally caches formatting per accessible paragraph. Use the Writer
    # document's cache so moving between paragraphs keeps the same page context.
    @property
    def _speakTextInfoState(self):
        return getattr(self._edit_speech_owner(), "_writerEditSpeechState", None)

    @_speakTextInfoState.setter
    def _speakTextInfoState(self, state):
        self._edit_speech_owner()._writerEditSpeechState = state

    def reportFocus(self):
        if not self.appModule.editing_writer(self.windowHandle):
            return super().reportFocus()
        if sayAll.SayAllHandler.isRunning():
            return

        try:
            info = self.makeTextInfo(textInfos.POSITION_SELECTION)
            if not info.isCollapsed:
                speech.speakPreselectedText(info.text)
                return
            info.expand(textInfos.UNIT_LINE)
            reason = controlTypes.OutputReason.CARET
            if self.role == Role.HEADING and config.conf["documentFormatting"]["reportHeadings"]:
                speech.speak(getPropertiesSpeech(
                    reason=reason, role=self.role, positionInfo_level=self.positionInfo.get("level"),
                ))
            speech.speakTextInfo(info, unit=textInfos.UNIT_LINE, reason=reason)
        except (RuntimeError, *OFFICE_ERRORS):
            # Writer may already have moved the caret out of this object.
            log.debugWarning("Could not read the new Writer caret line", exc_info=True)


class WriterReadingTextInfo(StoryTextInfo):
    def _setCaretOffset(self, offset):
        document = self.obj
        if document.passThrough and api.getFocusObject().treeInterceptor is document:
            try:
                document.story.move_to(offset)
            except OFFICE_ERRORS:
                log.debugWarning("Could not update the Writer caret during continuous reading", exc_info=True)


def next_writer_reading_chunk(previous):
    info = previous.copy()
    info.collapse(end=True)
    if not info.move(textInfos.UNIT_READINGCHUNK, 1, endPoint="end"):
        raise StopIteration
    return info


class WriterBrowseMode(StoryBrowseMode, SymphonyDocument):
    ElementsListDialog = WriterElementsList

    def __init__(self, obj):
        super().__init__(obj)
        self._passThrough = True

    def _connection(self):
        return self.rootNVDAObject.appModule.office

    def __contains__(self, obj):
        return obj.windowHandle == self.rootNVDAObject.windowHandle and super().__contains__(obj)

    def _get_currentFocusableNVDAObject(self):
        # gotoRange moves the edit caret before IA2 publishes its new focus object.
        # In that interval the previous paragraph can no longer answer a caret query.
        focus = api.getFocusObject()
        return focus if focus.windowHandle == self.rootNVDAObject.windowHandle else self.rootNVDAObject

    def toggle_mode(self):
        target = not self.passThrough
        self.passThrough = target
        if self.passThrough == target:
            self.disableAutoPassThrough = target
            browseMode.reportPassThrough(self, onlyIfChanged=False)
            log.debug("Writer mode switched to %s", "focus" if target else "browse")

    def _set_passThrough(self, state):
        if state == self.passThrough:
            return
        if state:
            try:
                self.story.move_to(self.reviewOffsets[0])
            except OFFICE_ERRORS:
                log.debugWarning("Could not restore the Writer edit caret", exc_info=True)
                ui.message(_("Could not move the Writer edit caret to this position."))
            super()._set_passThrough(state)
        else:
            try:
                document = self._connection().current()
                if document.kind != "writer":
                    raise LookupError("The focused document is not Writer")
                story = WriterStory(document)
                offset = story.view_offset() or 0
            except OFFICE_ERRORS:
                log.exception("Could not read Writer document through UNO")
                ui.message(_("Could not enter browse mode in this Writer document."))
                return
            self.story = story
            self.reviewOffsets = (offset, offset)
            super()._set_passThrough(state)

    def read_from_edit_caret(self):
        try:
            document = self._connection().current()
            if document.kind != "writer":
                raise LookupError("The focused document is not Writer")
            story = WriterStory(document)
            offset = story.view_offset()
            if offset is None:
                raise LookupError("The Writer edit caret is outside the available text")
        except OFFICE_ERRORS:
            log.debugWarning("Could not map the Writer edit caret to the document", exc_info=True)
            sayAll.SayAllHandler.readText(sayAll.CURSOR.CARET, startedFromScript=True)
            return
        self.story = story
        caret = WriterReadingTextInfo(self, Offsets(offset, offset))
        try:
            start = next_writer_reading_chunk(caret)
        except StopIteration:
            return
        # NVDA accepts an explicit range and continuation through its custom reader.
        sayAll.SayAllHandler.readText(
            sayAll.CURSOR.TABLE, start, next_writer_reading_chunk,
            shouldUpdateCaret=True, startedFromScript=True,
        )

    def makeTextInfo(self, position):
        if self.passThrough and self.story is not None and isinstance(position, Offsets):
            return WriterReadingTextInfo(self, position)
        if self.passThrough or self.story is None:
            return SymphonyDocumentTextInfo(self, position)
        return super().makeTextInfo(position)

    def event_treeInterceptor_gainFocus(self):
        if not self.passThrough:
            return super().event_treeInterceptor_gainFocus()
        if not isinstance(api.getFocusObject(), WriterEditingText):
            return SymphonyDocument.event_treeInterceptor_gainFocus(self)
        # The focused text object speaks the selection or line once.
        speech.speakObject(self.rootNVDAObject, reason=controlTypes.OutputReason.FOCUS)
        braille.handler.handleGainFocus(self)
        self.initAutoSelectDetection()

    def event_gainFocus(self, obj, nextHandler):
        if self.passThrough:
            # Let the native paragraph announce focus while editing. The
            # document's caret may already have left the previous paragraph.
            nextHandler()

    def _activatePosition(self, obj=None, info=None):
        offset = info._startOffset if info is not None else self.reviewOffsets[0]
        block = self.story.block_at(offset)
        link = next((item for item in block.links if item.start <= offset < item.end), None)
        if link is None:
            return
        try:
            document = self.story.document
            base, marker, name = link.target.partition("#")
            if marker and (not base or base == document.model.getURL()):
                bookmarks = document.model.getBookmarks()
                name = unquote(name)
                if bookmarks.hasByName(name):
                    anchor = bookmarks.getByName(name).getAnchor()
                    document.controller.getViewCursor().gotoRange(anchor.getStart(), False)
                    self._reportDestination()
                    return
            self.story.move_to(link.start)
            core.callLater(70, self._activateNativeLink, bool(marker and (not base or base == document.model.getURL())))
        except OFFICE_ERRORS:
            log.debugWarning("Could not activate the Writer hyperlink", exc_info=True)
            ui.message(_("Could not activate the link."))

    def _activateNativeLink(self, internal):
        if self.passThrough or api.getFocusObject().treeInterceptor is not self:
            return
        try:
            native = SymphonyDocumentTextInfo(self, textInfos.POSITION_CARET)
            text = native.NVDAObjectAtStart.IAccessibleTextObject
            hyperlink = text.QueryInterface(IA2.IAccessibleHypertext)
            index = hyperlink.hyperlinkIndex(native._start._startOffset)
            if index < 0:
                raise LookupError("The Writer edit caret is outside the link")
            hyperlink.hyperlink(index).doAction(0)
            if internal:
                core.callLater(100, self._reportDestination)
        except OFFICE_ERRORS:
            log.debugWarning("Could not activate the native Writer hyperlink", exc_info=True)
            ui.message(_("Could not activate the link."))

    def _reportDestination(self):
        if self.passThrough or api.getFocusObject().treeInterceptor is not self:
            return
        offset = self.story.view_offset()
        if offset is None:
            return
        self.selection = self.range(offset, offset)
        info = self.range(offset, offset)
        info.expand(textInfos.UNIT_LINE)
        speech.speakTextInfo(info, reason=controlTypes.OutputReason.CARET)



    @script(description=_("Move to the next link"), gesture="kb:tab")
    def script_tab(self, gesture):
        self._quickNavScript(gesture, "link", "next", _("No next link"), readUnit=None)

    @script(description=_("Move to the previous link"), gesture="kb:shift+tab")
    def script_shiftTab(self, gesture):
        self._quickNavScript(gesture, "link", "previous", _("No previous link"), readUnit=None)

    @script(description=_("Reload the LibreOffice document in browse mode"), gesture="kb:NVDA+f5")
    def script_reload(self, gesture):
        offset = self.reviewOffsets[0]
        try:
            self.story = WriterStory(self._connection().current())
        except OFFICE_ERRORS:
            ui.message(_("Could not reload the document."))
            return
        offset = min(offset, self.story.length - 1)
        self.selection = self.range(offset, offset)
        ui.message(_("Document reloaded."))

