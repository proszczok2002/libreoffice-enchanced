"""Browse Writer's full document while leaving the edit caret under Writer's control."""

from collections import defaultdict
from inspect import signature
from pathlib import Path
import re
from threading import Event
from time import monotonic
from urllib.parse import unquote, urlsplit
from urllib.request import url2pathname

import api
import braille
import browseMode
import config
import controlTypes
import core
import eventHandler
import inputCore
import queueHandler
import speech
import textInfos
import ui
import wx
from appModules.soffice import SymphonyDocument, SymphonyDocumentTextInfo, SymphonyText
from IAccessibleHandler import IA2
from keyboardHandler import KeyboardInputGesture
from logHandler import log
from speech import sayAll
try:
    from speech.extensions import pre_speechCanceled
except ImportError:
    pre_speechCanceled = None
from speech.speech import getPropertiesSpeech, getTextInfoSpeech
from textInfos.offsets import Offsets
from scriptHandler import script

from .accessOptions import allowed
from .editFeedback import TextSelectionFeedback, count_selected_characters, speak_selection_count
from .localization import translate as _
from .office import OFFICE_ERRORS, OfficeConnection, enumerate_uno, property_value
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


class WriterDocument:
    """Build a local review story while keeping all UNO ranges on the worker."""

    def __init__(self, document, is_current):
        self.document = document
        self.story = Story()
        self.anchors = {}
        self._text_groups = []
        self._individual_properties = set()
        self.last_list_id = None
        self.read_text(document.model.getText(), is_current)
        self.story.finish()

    @staticmethod
    def _methods(obj, *names):
        flag = getattr(type(obj), "_FlagAsMethod", None)
        if flag is not None:
            flag(obj, *names)

    def _properties(self, obj, names, defaults):
        self._methods(obj, "getPropertyValues", "getPropertyValue")
        if names not in self._individual_properties:
            try:
                values = obj.getPropertyValues(names)
                if len(values) == len(names):
                    return values
            except OFFICE_ERRORS:
                pass
            self._individual_properties.add(names)
        return tuple(property_value(obj, name, default) for name, default in zip(names, defaults))

    def read_text(self, text, is_current, fields=()):
        offsets = []
        self._text_groups.append((text, offsets))
        self._methods(text, "createEnumeration", "compareRegionStarts", "createTextCursorByRange")
        for element in enumerate_uno(text.createEnumeration()):
            if not is_current():
                break
            self._methods(element, "supportsService")
            if element.supportsService("com.sun.star.text.Paragraph"):
                block = self.add_paragraph(element, fields, is_current)
                offsets.append(block.start)
            elif element.supportsService("com.sun.star.text.TextTable"):
                self.add_table(element, fields, is_current)
        return offsets

    def add_paragraph(self, paragraph, fields, is_current):
        self._methods(paragraph, "getString", "createEnumeration", "getStart", "getEnd")
        list_id, level = self._properties(paragraph, ("ListId", "OutlineLevel"), ("", 0))
        level = int(level or 0)
        list_id = "" if level else (list_id or "")
        if level:
            fields = fields + (control(Role.HEADING, level=level),)
        if list_id:
            fields = fields + (control(Role.LIST, level=1), control(Role.LISTITEM))
        block = self.story.add(paragraph.getString(), fields)
        self.anchors[block.start] = paragraph
        if level:
            self.story.element("heading", block, level=level)
        if list_id:
            if list_id != self.last_list_id:
                self.story.element("list", block)
            self.story.element("listItem", block)
        self.last_list_id = list_id

        offset = 0
        preceding = []
        for portion in enumerate_uno(paragraph.createEnumeration()):
            if not is_current():
                break
            self._methods(portion, "getString")
            target, portion_type = self._properties(portion, ("HyperLinkURL", "TextPortionType"), ("", ""))
            if not target and portion_type != "Annotation":
                preceding.append(portion)
                continue
            # Plain portions only need their lengths if a later link or annotation has an offset.
            for earlier in preceding:
                if not is_current():
                    return block
                offset += len(earlier.getString())
            preceding.clear()
            value = portion.getString()
            size = len(value)
            if target and size:
                prior = block.links[-1] if block.links else None
                if prior and prior.target == target and prior.end == block.start + offset:
                    prior.end += size
                    prior.label += value
                else:
                    self.story.element("link", block, label=value, target=target, start=offset, end=offset + size)
            elif portion_type == "Annotation":
                note = property_value(portion, "TextField")
                comment = property_value(note, "Content", "") if note else ""
                if comment:
                    self.story.element("annotation", block, label=comment, start=offset, end=offset)
            offset += size
        return block

    def add_table(self, table, outer_fields, is_current):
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
        table_id = len(self.story.tables) + 1
        self.story.tables[table_id] = cells = {}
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
                if not is_current():
                    return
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
                start_index = len(self.story.blocks)
                cell_offsets = self.read_text(cell.getText(), is_current, fields)
                if len(self.story.blocks) == start_index:
                    block = self.story.add("", fields)
                    self.anchors[block.start] = cell.getStart()
                    cell_offsets.append(block.start)
                first_block = self.story.blocks[start_index]
                if first is None:
                    first = first_block
                for r in range(row, row + row_span):
                    for c in range(column, column + col_span):
                        cells[r, c] = (first_block.start, self.story.blocks[-1].end + 1)
                        if row <= header_rows:
                            headers[c] = cell.getString()
        if first is not None:
            self.story.element("table", first, label=table.getName())

    def move_to(self, offset, is_current):
        block = self.story.block_at(offset)
        anchor = self.anchors.get(block.start)
        if anchor is None:
            return False
        # Both the review story and UNO count Unicode code points.
        count = max(0, min(offset - block.start, len(block.text)))
        cursor = anchor.getText().createTextCursorByRange(anchor.getStart())
        while count:
            length = min(count, 32767)
            if not cursor.goRight(length, False):
                break
            count -= length
        if not is_current():
            return False
        self.document.controller.getViewCursor().gotoRange(cursor, False)
        return True

    def offset_of_range(self, position, is_current):
        start = position.getStart()
        for text, offsets in self._text_groups:
            if not is_current():
                return None
            try:
                low, high = 0, len(offsets)
                while low < high:
                    if not is_current():
                        return None
                    middle = (low + high) // 2
                    anchor = self.anchors[offsets[middle]]
                    if text.compareRegionStarts(anchor, start) < 0:
                        high = middle
                    else:
                        low = middle + 1
                if not low:
                    continue
                block = self.story.block_at(offsets[low - 1])
                anchor = self.anchors[block.start]
                if text.compareRegionStarts(anchor.getEnd(), start) > 0:
                    continue
                selection = text.createTextCursorByRange(anchor.getStart())
                selection.gotoRange(start, True)
                return block.start + min(len(selection.getString()), len(block.text))
            except OFFICE_ERRORS:
                # A text range from another table cell is outside this XText.
                continue
        return None

    def view_offset(self, is_current):
        return self.offset_of_range(self.document.controller.getViewCursor(), is_current)

    def prepare_link(self, link, is_current):
        base, marker, name = link.target.partition("#")
        internal = bool(marker and (not base or base == self.document.model.getURL()))
        if internal:
            bookmarks = self.document.model.getBookmarks()
            name = unquote(name)
            if bookmarks.hasByName(name):
                anchor = bookmarks.getByName(name).getAnchor()
                if is_current():
                    self.document.controller.getViewCursor().gotoRange(anchor.getStart(), False)
                return False, self.offset_of_range(anchor, is_current)
        if not self.move_to(link.start, is_current):
            raise LookupError("The Writer hyperlink position is no longer available")
        return True, internal


class WriterOfficeConnection(OfficeConnection):
    # Registered COM activation can wait indefinitely inside installed NVDA.
    # The private bridge targets the open Writer process and bounds connection waits.
    def __init__(self, process_id):
        super().__init__(process_id)
        self.writer_documents = {}
        self._prepared = None

    def close(self):
        self._prepared = None
        self.writer_documents.clear()
        super().close()

    @staticmethod
    def _saved_revision(model):
        try:
            if model.isModified():
                return None
            url = model.getURL()
            parts = urlsplit(url)
            if parts.scheme != "file" or parts.netloc or parts.query or parts.fragment:
                return None
            if model.getUndoManager().isRedoPossible():
                # Undo can restore the saved state while replacing paragraph ranges.
                return None
            recorded = Path(url2pathname(parts.path)).stat()
        except OFFICE_ERRORS:
            return None
        return url, recorded.st_ino, recorded.st_size, recorded.st_mtime_ns, recorded.st_ctime_ns

    def prepare_writer(self, cache_key, is_current):
        document = self.current()
        if document.kind != "writer":
            return
        revision = self._saved_revision(document.model)
        if revision is None or not is_current():
            return
        if self._prepared is not None and self._prepared[:2] == (cache_key, revision):
            return
        self._prepared = None
        next_check = monotonic() + 0.25
        unchanged = True

        def still_saved():
            nonlocal next_check, unchanged
            if unchanged and is_current():
                now = monotonic()
                if now >= next_check:
                    unchanged = not document.model.isModified()
                    next_check = now + 0.25
                return unchanged
            return False

        writer = WriterDocument(document, still_saved)
        if still_saved() and self._saved_revision(document.model) == revision:
            self._prepared = (cache_key, revision, writer)
            log.debug("Prepared the saved Writer document in the background")

    def read_writer(self, token, locate_caret, is_current, cache_key=None, refresh=False):
        document = self.current()
        if document.kind != "writer":
            raise LookupError("The focused document is not Writer")
        revision = self._saved_revision(document.model) if cache_key is not None else None
        if revision is None and self._prepared is not None and self._prepared[0] is cache_key:
            self._prepared = None
        writer = None
        if not refresh and revision is not None and self._prepared is not None:
            prepared_key, prepared_revision, prepared_writer = self._prepared
            if prepared_key is cache_key and prepared_revision == revision:
                writer = prepared_writer
                writer.document = document
                log.debug("Reused the prepared Writer document")
        if writer is None:
            writer = WriterDocument(document, is_current)
            if revision is not None and is_current() and self._saved_revision(document.model) == revision:
                self._prepared = (cache_key, revision, writer)
        if not is_current():
            return None
        offset = writer.view_offset(is_current) if locate_caret else None
        if not is_current():
            return None
        self.writer_documents[token] = writer
        return writer.story, offset

    def discard_writer(self, token):
        self.writer_documents.pop(token, None)


class WriterEditingText(TextSelectionFeedback, SymphonyText):
    """Report the edit caret when Writer changes accessible text objects."""

    def _caretScriptPostMovedHelper(self, speakUnit, gesture, info=None):
        if (
            info is None
            and speakUnit == textInfos.UNIT_CHARACTER
            and isinstance(gesture, KeyboardInputGesture)
            and not gesture.modifiers
            and gesture.mainKeyName in ("leftArrow", "rightArrow")
            and self.appModule.editing_writer(self.windowHandle)
        ):
            # A paragraph boundary queues focus on a new text object. Let that
            # specific focus event speak the character at its own caret.
            target = eventHandler.lastQueuedFocusObject
            if (
                isinstance(target, WriterEditingText)
                and target != self
                and target.appModule is self.appModule
                and target.windowHandle == self.windowHandle
                and eventHandler.isPendingEvents("gainFocus", target)
            ):
                target._writer_focus_unit = speakUnit
                speech.clearTypedWordBuffer()
                return
        return super()._caretScriptPostMovedHelper(speakUnit, gesture, info)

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
        unit = vars(self).pop("_writer_focus_unit", textInfos.UNIT_LINE)
        if self._suppress_selection_focus():
            return
        if not self.appModule.editing_writer(self.windowHandle):
            return super().reportFocus()
        if sayAll.SayAllHandler.isRunning():
            return

        try:
            info = self.makeTextInfo(textInfos.POSITION_SELECTION)
            if not info.isCollapsed:
                speech.speakPreselectedText(info.text)
                return
            info.expand(unit)
            reason = controlTypes.OutputReason.CARET
            if (
                unit == textInfos.UNIT_LINE and self.role == Role.HEADING
                and config.conf["documentFormatting"]["reportHeadings"]
            ):
                heading = getPropertiesSpeech(
                    reason=reason, role=self.role, positionInfo_level=self.positionInfo.get("level"),
                )
                for sequence in getTextInfoSpeech(info, unit=unit, reason=reason):
                    speech.speak(heading + sequence)
                    heading = []
            else:
                speech.speakTextInfo(info, unit=unit, reason=reason)
        except (RuntimeError, *OFFICE_ERRORS):
            # Writer may already have moved the caret out of this object.
            log.debugWarning("Could not read the new Writer caret position", exc_info=True)


class WriterReadingTextInfo(StoryTextInfo):
    def _setCaretOffset(self, offset):
        document = self.obj
        if document.passThrough and document._has_focus():
            document._move_in_writer(lambda writer, current: writer.move_to(offset, current))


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
        self._worker = obj.appModule.writer_worker
        self._snapshot = None
        self._load_request = None
        self._move_request = None
        if pre_speechCanceled is not None:
            pre_speechCanceled.register(self._speech_canceled)
        inputCore.decide_executeGesture.register(self._check_pending_browse)

    def __contains__(self, obj):
        return obj.windowHandle == self.rootNVDAObject.windowHandle and super().__contains__(obj)

    def _get_currentFocusableNVDAObject(self):
        # gotoRange moves the edit caret before IA2 publishes its new focus object.
        focus = api.getFocusObject()
        return focus if focus.windowHandle == self.rootNVDAObject.windowHandle else self.rootNVDAObject

    def _has_focus(self):
        focus = api.getFocusObject()
        return focus is not None and focus.treeInterceptor is self

    def _release_snapshot(self, snapshot):
        if snapshot is not None:
            self._worker.submit(lambda office: office.discard_writer(snapshot), lambda: True)

    def _cancel_loading(self):
        if self._load_request is not None:
            token = self._load_request[1]
            token.set()
            self._load_request = None
            self._release_snapshot(token)

    def _check_pending_browse(self, gesture):
        if not isinstance(gesture, KeyboardInputGesture):
            return True
        request = self._load_request
        if (
            pre_speechCanceled is None and gesture.speechEffectWhenExecuted == inputCore.InputGesture.SPEECHEFFECT_CANCEL
        ):
            if self.passThrough:
                self._move_request = None
            if request is not None and request[0] == "read" and not request[1].is_set():
                request[1].set()
                queueHandler.queueFunction(queueHandler.eventQueue, self._cancel_request, request)
        if (
            request is not None
            and request[0] == "browse"
            and not request[1].is_set()
            and not gesture.isModifier
            and "kb:nvda+space" not in gesture.normalizedIdentifiers
        ):
            # The key will run in focus mode. Discard the snapshot it might invalidate.
            request[1].set()
            queueHandler.queueFunction(queueHandler.eventQueue, self._cancel_request, request)
        return True

    def _cancel_request(self, request):
        if self._load_request is request:
            self._cancel_loading()

    def _speech_canceled(self):
        if self.passThrough:
            self._move_request = None
        if self._load_request is not None and self._load_request[0] == "read":
            self._cancel_loading()

    def event_treeInterceptor_loseFocus(self):
        self._cancel_loading()
        self._move_request = None

    def terminate(self):
        if pre_speechCanceled is not None:
            pre_speechCanceled.unregister(self._speech_canceled)
        inputCore.decide_executeGesture.unregister(self._check_pending_browse)
        self.event_treeInterceptor_loseFocus()
        self._release_snapshot(self._snapshot)
        self._snapshot = None
        super().terminate()

    def _load_story(self, purpose, on_ready, on_failure):
        self._cancel_loading()
        self._move_request = None
        token = Event()
        request = self._load_request = (purpose, token)

        def is_current():
            return self._load_request is request and not token.is_set()

        def completed(result):
            if not is_current():
                return
            self._load_request = None
            if not self._has_focus():
                self._release_snapshot(token)
                return
            if result is None or (purpose == "read" and result[1] is None):
                self._release_snapshot(token)
                on_failure()
                return
            self._release_snapshot(self._snapshot)
            self._snapshot = token
            self.story, offset = result
            on_ready(offset)

        root = self.rootNVDAObject
        key = root.appModule.writer_cache_key(root)
        self._worker.submit(
            lambda office: office.read_writer(token, purpose != "reload", is_current, key, refresh=purpose == "reload"),
            is_current,
            completed,
        )

        def report_progress():
            if is_current() and self._has_focus():
                ui.message(_("Preparing the Writer document."))

        core.callLater(350, report_progress)

    def _move_in_writer(self, action, on_done=None):
        snapshot = self._snapshot
        if snapshot is None:
            if on_done is not None:
                on_done(None)
            return
        request = self._move_request = object()

        def is_current():
            return self._move_request is request and self._snapshot is snapshot

        def completed(result):
            if is_current() and self._has_focus():
                on_done(result)

        self._worker.submit(
            lambda office: action(office.writer_documents[snapshot], is_current),
            is_current,
            completed if on_done is not None else None,
        )
        return request

    def toggle_mode(self):
        if self._load_request is not None and self._load_request[0] == "browse":
            self._cancel_loading()
            browseMode.reportPassThrough(self, onlyIfChanged=False)
            return
        self.passThrough = not self.passThrough

    def _finish_switch(self, state):
        super()._set_passThrough(state)
        self.disableAutoPassThrough = state
        browseMode.reportPassThrough(self, onlyIfChanged=False)
        log.debug("Writer mode switched to %s", "focus" if state else "browse")

    def _set_passThrough(self, state):
        if state == self.passThrough:
            return
        if state:
            self._cancel_loading()
            offset = self.reviewOffsets[0]

            def finish_focus(moved):
                if not moved:
                    ui.message(_("Could not move the Writer edit caret to this position."))
                self._finish_switch(True)

            self._move_in_writer(lambda writer, current: writer.move_to(offset, current), finish_focus)
        else:
            def start_browse(offset):
                self.reviewOffsets = (offset or 0,) * 2
                self._finish_switch(False)

            self._load_story("browse", start_browse, lambda: ui.message(
                _("Could not enter browse mode in this Writer document."),
            ))

    def read_from_edit_caret(self):
        self._load_story(
            "read",
            self._start_reading,
            lambda: self._read_text(sayAll.CURSOR.CARET),
        )

    def _start_reading(self, offset):
        caret = WriterReadingTextInfo(self, Offsets(offset, offset))
        try:
            start = next_writer_reading_chunk(caret)
        except StopIteration:
            return
        self._read_text(sayAll.CURSOR.TABLE, start, next_writer_reading_chunk, shouldUpdateCaret=True)

    @staticmethod
    def _read_text(*args, **options):
        read = sayAll.SayAllHandler.readText
        if "startedFromScript" in signature(read).parameters:
            options["startedFromScript"] = True
        read(*args, **options)

    def makeTextInfo(self, position):
        if self.passThrough and self.story is not None and isinstance(position, Offsets):
            return WriterReadingTextInfo(self, position)
        if self.passThrough or self.story is None:
            return SymphonyDocumentTextInfo(self, position)
        return super().makeTextInfo(position)

    def event_treeInterceptor_gainFocus(self):
        if not self.passThrough:
            return super().event_treeInterceptor_gainFocus()
        root = self.rootNVDAObject
        if root.appModule.text_selection_pending(root.windowHandle, include_reported=True):
            braille.handler.handleGainFocus(self)
            self.initAutoSelectDetection()
            return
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
        def prepared(result):
            if result is None:
                ui.message(_("Could not activate the link."))
                return
            activate_native, position = result
            if activate_native:
                core.callLater(70, self._activateNativeLink, position, request)
            else:
                self._report_destination(position)

        request = self._move_in_writer(lambda writer, current: writer.prepare_link(link, current), prepared)

    def _activateNativeLink(self, internal, request):
        if self.passThrough or self._move_request is not request or not self._has_focus():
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
                core.callLater(100, self._read_destination, request)
        except OFFICE_ERRORS:
            log.debugWarning("Could not activate the native Writer hyperlink", exc_info=True)
            ui.message(_("Could not activate the link."))

    def _read_destination(self, request):
        if not self.passThrough and self._move_request is request and self._has_focus():
            self._move_in_writer(lambda writer, current: writer.view_offset(current), self._report_destination)

    def _report_destination(self, offset):
        if offset is None or self.passThrough:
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

    def select_all_in_browse(self):
        if (
            self.passThrough or self.story is None or not self._has_focus()
            or not allowed("writer", "textEditing")
        ):
            return False
        self.selection = self.makeTextInfo(textInfos.POSITION_ALL)
        # The virtual story ends with an artificial line separator.
        speak_selection_count(max(0, count_selected_characters(self.story.text) - 1))
        return True

    @script(gesture="kb:control+a")
    def script_selectAll(self, gesture):
        if self.select_all_in_browse() or not self._has_focus():
            return
        if self.passThrough:
            # NVDA can queue this script while the document is still in browse mode.
            self.rootNVDAObject.appModule.script_officeSelectText(gesture)
        else:
            return super().script_selectAll(gesture)

    @script(description=_("Reload the LibreOffice document in browse mode"), gesture="kb:NVDA+f5")
    def script_reload(self, gesture):
        def reloaded(_offset):
            offset = min(self.reviewOffsets[0], self.story.length - 1)
            self.selection = self.range(offset, offset)
            ui.message(_("Document reloaded."))

        self._load_story("reload", reloaded, lambda: ui.message(_("Could not reload the document.")))
