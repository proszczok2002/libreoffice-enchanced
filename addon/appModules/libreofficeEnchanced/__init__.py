"""LibreOffice-specific commands layered over NVDA's built-in app module."""

import re

import api
import braille
import controlTypes
import core
import textInfos
import treeInterceptorHandler
import ui
import winUser
import wx
from appModules.soffice import AppModule as SofficeAppModule, SymphonyDocument, SymphonyText
from keyboardHandler import KeyboardInputGesture
from logHandler import log
from scriptHandler import getLastScriptRepeatCount, script

from .accessOptions import allowed
from .calc import CalcAccess
from .draw import SlideSpeech, page_element_providers, read_pages, slide_show
from .editFeedback import (
    EDIT_ERRORS, MAX_EDIT_TEXT, can_capture_deletion, confirmed_deletion, is_editor,
    scan_writer_selection, selected_text, selection_summary, speak_deleted, speak_selection,
)
from .elements import show_elements
from .grid import GridAccess
from .localization import translate as _
from .office import OFFICE_ERRORS, OfficeWorker, property_value
from .writerModel import WriterBrowseMode, WriterEditingText, WriterOfficeConnection


CATEGORY = "libreoffice enchanced"
TITLE_KIND = re.compile(r"LibreOffice (Writer|Calc|Impress|Draw|Base|Math)\b", re.IGNORECASE)
FRAME_CLASSES = ("SALFRAME", "SALSUBFRAME", "SALTMPSUBFRAME")
GRID_ROLES = (controlTypes.Role.TABLECELL, controlTypes.Role.TABLEROWHEADER, controlTypes.Role.TABLECOLUMNHEADER)
SYSTEM_WIN32 = 1
DIRECTIONS = {"leftArrow": (-1, 0), "rightArrow": (1, 0), "upArrow": (0, -1), "downArrow": (0, 1)}


def window_kind(window):
    matches = TITLE_KIND.findall(winUser.getWindowText(window) or "")
    return matches[-1].lower() if matches else None


def is_writer_document(obj):
    if obj.windowClassName not in FRAME_CLASSES or obj.role not in (
        controlTypes.Role.DOCUMENT, controlTypes.Role.TEXTFRAME,
    ):
        return False
    if obj.role == controlTypes.Role.DOCUMENT and window_kind(obj.windowHandle) == "writer":
        return True
    # Writer exposes a page-relative caret position. Calc also has total-pages.
    return "cursor-position-in-page-horizontal" in getattr(obj, "IA2Attributes", {})


class AppModule(SofficeAppModule):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._initialize_office_access()

    def _initialize_office_access(self):
        self.office_background = OfficeWorker(self.processID)
        self.writer_worker = OfficeWorker(self.processID, WriterOfficeConnection)
        self._prepared_writer = None
        self._writer_cache_key = None
        self._slide_probe = None
        self._text_deletion = self._writer_selection = None
        self._view = object()
        self._focus_request = self._slide_read = self._elements_request = None
        self.calc = CalcAccess()
        self.base = GridAccess()
        self.slides = SlideSpeech()
        self.window = None
        self.kind = None
        self.writer_root = None
        self.is_grid = False
        self.in_show = False

    def terminate(self):
        self._slide_probe = None
        self._prepared_writer = None
        self._writer_cache_key = None
        self.writer_worker.close()
        self.office_background.close()
        super().terminate()

    def chooseNVDAObjectOverlayClasses(self, obj, clsList):
        super().chooseNVDAObjectOverlayClasses(obj, clsList)
        if (
            allowed("writer")
            and obj.role in (controlTypes.Role.PARAGRAPH, controlTypes.Role.HEADING)
            and any(issubclass(cls, SymphonyText) for cls in clsList)
        ):
            clsList.insert(0, WriterEditingText)

    def event_NVDAObject_init(self, obj):
        super().event_NVDAObject_init(obj)
        if allowed("writer", "writerReading") and is_writer_document(obj):
            obj.treeInterceptorClass = WriterBrowseMode

    def event_gainFocus(self, obj, nextHandler):
        previous = self.window, self.kind, self.is_grid
        was_impress = self.kind == "impress" or self.in_show
        showing = self.in_show and self.window == obj.windowHandle
        self._slide_probe = None
        self.window = obj.windowHandle
        self.kind = None
        self.writer_root = None
        self.is_grid = False
        possible_show = False
        if obj.windowClassName in FRAME_CLASSES:
            self.kind = window_kind(self.window)
            if allowed("writer") and self.kind in (None, "writer"):
                self.writer_root = next(
                    (candidate for candidate in (*api.getFocusAncestors(), obj)
                     if candidate.windowHandle == self.window and is_writer_document(candidate)),
                    None,
                )
                if self.writer_root is not None:
                    self.kind = "writer"
            self.is_grid = obj.role in GRID_ROLES
            possible_show = self.kind is None and obj.windowClassName in ("SALFRAME", "SALTMPSUBFRAME")
        check_show = allowed("impress", "impressSlides") and (self.kind == "impress" or possible_show)
        self.in_show = showing and check_show
        if self.in_show:
            self.kind = "impress"
        changed_view = previous != (self.window, self.kind, self.is_grid)
        if changed_view:
            self._view = object()
            self._slide_read = None
        self._focus_request = object()

        nextHandler()
        self._prepare_writer()
        if check_show:
            self._slide_probe = object()
            core.callLater(100, self._probe_show, self._slide_probe)
        elif was_impress:
            self.office_background.submit(lambda office: self.slides.reset(), lambda: True)

        if self.kind == "calc" and self.is_grid and allowed("calc", "calcHeaders") and self.calc.headers:
            request, window = self._focus_request, self.window
            self._submit_view(
                lambda office: self.calc.header_message(self._current_document(office, "calc", window), window),
                self._speak, current=lambda: self._focus_request is request, quiet=True,
            )

    def event_appModule_loseFocus(self):
        self._text_deletion = self._writer_selection = None
        self._view = object()
        self._slide_probe = self._slide_read = None
        handler = getattr(super(), "event_appModule_loseFocus", None)
        if handler is not None:
            handler()

    def writer_cache_key(self, root):
        return self._writer_cache_key if root is self._prepared_writer else None

    def invalidate_writer_preparation(self):
        if self._prepared_writer is not None:
            self._writer_cache_key = object()

    def _prepare_writer(self):
        root = self.writer_root
        if root is None or root is self._prepared_writer or not (
            allowed("writer", "writerReading") and allowed("writer", "writerPreparation")
        ):
            return
        self._prepared_writer = root
        key = self._writer_cache_key = object()
        core.callLater(175, self._start_writer_preparation, root, key)

    def _start_writer_preparation(self, root, key):
        def is_current():
            return self.writer_root is root and self._writer_cache_key is key

        focus = api.getFocusObject()
        if is_current() and focus is not None and focus.appModule is self and focus.windowHandle == root.windowHandle:
            self.writer_worker.submit(lambda office: office.prepare_writer(key, is_current), is_current)
        elif self._writer_cache_key is key:
            self._prepared_writer = self._writer_cache_key = None

    def _probe_show(self, request):
        def current():
            return self._slide_probe is request

        def check(office):
            showing = bool(slide_show(office.current()))
            if not showing:
                self.slides.reset()
            return showing

        def report(showing):
            self.in_show = showing
            if showing:
                self.kind = "impress"
                self._schedule_slide_report(0)

        if current():
            self._submit_view(check, report, current=current, quiet=True)

    @staticmethod
    def _current_document(office, kind, expected_window=None):
        document = office.current()
        if document.kind != kind:
            raise LookupError("The focused LibreOffice document has changed")
        if expected_window is not None:
            container = document.controller.getFrame().getContainerWindow()
            window = container.getWindowHandle((), SYSTEM_WIN32)
            if window != expected_window:
                root = winUser.getAncestor(expected_window, winUser.GA_ROOT)
                if not root or not window or winUser.getAncestor(window, winUser.GA_ROOT) != root:
                    raise LookupError("The focused LibreOffice window has changed")
        return document

    def _submit_view(self, action, report, *, current=None, quiet=False):
        view, window = self._view, self.window

        def is_current():
            return self._view is view and (current is None or current())

        def completed(result):
            focus = api.getFocusObject()
            if focus is None or focus.appModule is not self or focus.windowHandle != window:
                return
            if result is not None:
                report(result[0])
            elif not quiet:
                ui.message(_("Could not read this LibreOffice view."))

        self.office_background.submit(lambda office: (action(office),), is_current, completed)

    @staticmethod
    def _speak(message):
        if message:
            ui.message(message)

    @staticmethod
    def _speak_messages(messages):
        for message in messages:
            if message:
                ui.message(message)

    @staticmethod
    def _show_text(result, *, html=False):
        title, text = result
        if title is None:
            ui.message(text)
        else:
            ui.browseableMessage(text, title=title, isHtml=html)

    def _open_elements(self, title, provider):
        request = self._elements_request = object()
        kind, window = self.kind, self.window

        def prepare(office):
            document = self._current_document(office, kind, window if kind == "calc" else None)
            providers = tuple(provider(document).items())
            office.elements = request, providers, None, []
            return tuple(label for label, _ in providers)

        def display(categories):
            def load(category, dialog_current, completed):
                def current():
                    return self._elements_request is request and self.window == window and dialog_current()

                def get_entries(office):
                    stored = office.elements
                    if stored is None or stored[0] is not request:
                        raise LookupError("The LibreOffice elements list is out of date")
                    providers = stored[1]
                    entries = list(providers[category][1]())
                    office.elements = request, providers, category, entries
                    return [entry.label for entry in entries]

                self.office_background.submit(get_entries, current, completed)

            def finish(selection):
                if self._elements_request is request:
                    self._elements_request = None

                def choose(office):
                    stored = office.elements
                    if stored is None or stored[0] is not request:
                        return True
                    office.elements = None
                    if selection is not None and self.window == window:
                        category, index = selection
                        if stored[2] == category:
                            stored[3][index].move()
                    return True

                def completed(result):
                    if result is None and selection is not None and self.window == window:
                        ui.message(_("Could not move to this element."))

                self.office_background.submit(choose, lambda: True, completed)

            def open_dialog():
                focus = api.getFocusObject()
                if self._elements_request is request and focus is not None and focus.appModule is self and focus.windowHandle == window:
                    show_elements(title, categories, load, finish)
                else:
                    finish(None)

            wx.CallAfter(open_dialog)

        self._submit_view(prepare, display, current=lambda: self._elements_request is request)

    def getScript(self, gesture):
        bound = super().getScript(gesture)
        if bound is None:
            return None
        name = bound.__name__
        kind = self.kind
        grid = kind in ("calc", "base") and self.is_grid
        if name in ("script_officeDeleteText", "script_officeSelectWriterText"):
            try:
                focus = self._editing_feedback_focus()
                if focus is None:
                    return None
                if name == "script_officeSelectWriterText" and not (
                    self.kind == "writer" and isinstance(focus, WriterEditingText)
                    and self.editing_writer(self.window) and (focus.flowsFrom or focus.flowsTo)
                ):
                    return None
            except EDIT_ERRORS:
                return None
            return bound
        if name == "script_readWriter":
            return bound if allowed("writer", "writerReading") and self.editing_writer(self.window) else None
        if name == "script_officeBrowse":
            if self.writer_root is not None:
                return bound if allowed("writer", "writerReading") else None
            if grid or kind in ("draw", "impress", "math"):
                return bound if allowed(kind, kind + "Reading") else None
            return None
        if name == "script_officeElements":
            if grid or kind in ("draw", "impress", "math"):
                feature = "baseRow" if kind == "base" else kind + "Elements"
                return bound if allowed(kind, feature) else None
            return None
        if name in ("script_officeColumnHeader", "script_officeRowHeader", "script_officeNote"):
            feature = "calcNotes" if name == "script_officeNote" else "calcHeaders"
            return bound if kind == "calc" and self.is_grid and allowed(kind, feature) else None
        if name == "script_officeTableMove":
            return bound if grid and allowed(kind, kind + "Reading") else None
        if name == "script_officeArrow":
            reviewing = (
                kind == "calc" and self.calc.active_review(self.window)
                or kind == "base" and self.base.active(self.window)
            )
            return bound if self.in_show or (grid and reviewing and allowed(kind, kind + "Reading")) else None
        if name == "script_officeSlideMove":
            return bound if self.in_show else None
        if name == "script_officeSpeakerNotes":
            return bound if self.in_show and allowed("impress", "impressNotes") else None
        return bound

    def _run(self, action):
        try:
            action()
        except OFFICE_ERRORS:
            log.debugWarning("Could not access the current LibreOffice view", exc_info=True)
            ui.message(_("Could not read this LibreOffice view."))

    def _editing_feedback_focus(self):
        focus = api.getFocusObject()
        if focus is None or focus.appModule is not self or self.in_show or not is_editor(focus):
            return None
        kind = self.kind
        if kind is None:
            owner = winUser.getAncestor(focus.windowHandle, winUser.GA_ROOTOWNER)
            kind = window_kind(owner) if owner else None
        if kind is None or not allowed(kind, "textEditing"):
            return None
        interceptor = focus.treeInterceptor
        if isinstance(interceptor, WriterBrowseMode) and not interceptor.passThrough:
            return None
        return focus

    @script(gestures=[
        "kb:delete", "kb:numpadDelete", "kb:control+delete", "kb:control+numpadDelete",
        "kb:backspace", "kb:control+backspace",
    ])
    def script_officeDeleteText(self, gesture):
        focus = self._editing_feedback_focus()
        if focus is None:
            gesture.send()
            return
        try:
            backward = gesture.mainKeyName.casefold() == "backspace"
            before = (
                focus.makeTextInfo(textInfos.POSITION_ALL).text
                if can_capture_deletion(focus, backward)
                else ""
            )
        except EDIT_ERRORS:
            before = ""
        if not before or len(before) > MAX_EDIT_TEXT:
            native = focus.getScript(gesture)
            if native is None:
                gesture.send()
            else:
                native(gesture)
            return

        previous = self._text_deletion
        if previous is not None:
            previous(False)
        window = focus.windowHandle

        def finish(retry=True, attempt=0):
            if self._text_deletion is not finish:
                return
            try:
                current = self._editing_feedback_focus()
                if current is not None and current == focus and current.windowHandle == window:
                    after = current.makeTextInfo(textInfos.POSITION_ALL).text
                    if after == before and retry and attempt < 6:
                        core.callLater(25, finish, True, attempt + 1)
                        return
                    removed = confirmed_deletion(current, before, after)
                    if removed:
                        speak_deleted(removed)
                        braille.handler.handleCaretMove(current)
            except EDIT_ERRORS:
                pass
            self._text_deletion = None

        self._text_deletion = finish
        gesture.send()
        core.callLater(25, finish)

    def cancel_writer_selection(self):
        self._writer_selection = None

    def writer_selection_pending(self, window):
        return self._writer_selection is not None and self._writer_selection[0] == window

    @script(gesture="kb:control+a")
    def script_officeSelectWriterText(self, gesture):
        window = self.window
        request = (window, object())
        self._writer_selection = request
        gesture.send()
        core.callLater(45, self._fetch_writer_selection, request)
        core.callLater(150, self._scan_writer_selection, request)
        core.callLater(20000, self._report_writer_selection, request, None)

    def _fetch_writer_selection(self, request):
        window, _token = request

        def read(office):
            document = self._current_document(office, "writer", window)
            return selection_summary(document.controller.getViewCursor().getString())

        self._submit_view(
            read, lambda summary: self._report_writer_selection(request, summary),
            current=lambda: self._writer_selection is request, quiet=True,
        )

    def _scan_writer_selection(self, request):
        if self._writer_selection is not request:
            return
        focus = self._editing_feedback_focus()
        if focus is None or focus.windowHandle != request[0]:
            return
        paragraphs = scan_writer_selection(focus)

        def step():
            if self._writer_selection is not request:
                return
            try:
                for _index in range(4):
                    next(paragraphs)
            except StopIteration as done:
                if done.value:
                    self._report_writer_selection(request, done.value)
                return
            except EDIT_ERRORS:
                return
            core.callLater(1, step)

        step()

    def _report_writer_selection(self, request, summary):
        if self._writer_selection is not request:
            return
        self._writer_selection = None
        focus = self._editing_feedback_focus()
        if focus is None or focus.windowHandle != request[0] or not self.editing_writer(request[0]):
            return
        try:
            local = selected_text(focus)
        except EDIT_ERRORS:
            return
        if local:
            if summary and summary[0]:
                speak_selection(summary)
            else:
                ui.message(_("Text selected"))

    def editing_writer(self, window):
        if self.writer_root is None or self.window != window:
            return False
        focus = api.getFocusObject()
        if focus.appModule is not self or focus.windowHandle != window:
            return False
        interceptor = focus.treeInterceptor
        return interceptor is None or interceptor.passThrough

    def _get_writer_mode(self, focus):
        interceptor = focus.treeInterceptor
        if isinstance(interceptor, WriterBrowseMode):
            return interceptor

        root = self.writer_root
        active = root.treeInterceptor
        if isinstance(active, WriterBrowseMode):
            interceptor = active
        elif active is None:
            root.treeInterceptorClass = WriterBrowseMode
            interceptor = treeInterceptorHandler.update(root, force=True)
        else:
            if type(active) is not SymphonyDocument or active.rootNVDAObject != root:
                raise LookupError("Another component manages this accessible document")
            # Prepare the replacement before retiring the native interceptor.
            interceptor = WriterBrowseMode(root)
            if not interceptor.isAlive or focus not in interceptor:
                raise LookupError("The Writer document is no longer focused")
            if interceptor.shouldPrepare:
                interceptor.prepare()
            treeInterceptorHandler.killTreeInterceptor(active)
            treeInterceptorHandler.runningTable.add(interceptor)
            log.debug("Replaced the native Writer document interceptor")

        if not isinstance(interceptor, WriterBrowseMode) or focus not in interceptor:
            raise LookupError("Could not attach to the focused Writer document")
        root.treeInterceptorClass = WriterBrowseMode
        root.treeInterceptor = focus.treeInterceptor = interceptor
        return interceptor

    @script(gestures=["kb(desktop):NVDA+downArrow", "kb(laptop):NVDA+a"], speakOnDemand=True)
    def script_readWriter(self, gesture):
        focus = api.getFocusObject()
        if self.editing_writer(focus.windowHandle):
            self._run(lambda: self._get_writer_mode(focus).read_from_edit_caret())

    @script(description=_("Toggle reading in the current LibreOffice document"), category=CATEGORY, gesture="kb:NVDA+space")
    def script_officeBrowse(self, gesture):
        if self.writer_root is not None:
            focus = api.getFocusObject()
            if focus.appModule is self and focus.windowHandle == self.writer_root.windowHandle:
                try:
                    self._get_writer_mode(focus).toggle_mode()
                except OFFICE_ERRORS:
                    log.debugWarning("Could not switch Writer mode", exc_info=True)
                    ui.message(_("Could not enter browse mode in this Writer document."))
            return

        window, kind = self.window, self.kind
        if kind == "base":
            focus = api.getFocusObject()
            self._run(lambda: self._toggle_base(focus, window))
        elif kind == "calc":
            self._submit_view(
                lambda office: self.calc.toggle_review(self._current_document(office, kind, window), window),
                self._speak_messages,
            )
        elif kind in ("draw", "impress"):
            self._submit_view(
                lambda office: read_pages(self._current_document(office, kind)),
                lambda result: self._show_text(result, html=True),
            )
        elif kind == "math":
            def formula(office):
                document = self._current_document(office, kind)
                return _("Formula"), property_value(document.model, "Formula", "") or _("Empty formula")

            self._submit_view(formula, self._show_text)

    def _toggle_base(self, focus, window):
        row, column = focus.rowNumber, focus.columnNumber
        self._submit_view(
            lambda office: self.base.toggle(office, window, row, column),
            self._speak_messages,
        )

    @script(description=_("Open the LibreOffice Elements List"), category=CATEGORY, gesture="kb:NVDA+f7")
    def script_officeElements(self, gesture):
        if self.kind == "base":
            focus = api.getFocusObject()
            self._run(lambda: self._read_base_row(focus, self.window))
        elif self.kind == "calc":
            self._open_elements(_("Calc Elements List"), self.calc.element_providers)
        elif self.kind in ("draw", "impress"):
            self._open_elements(_("LibreOffice Elements List"), page_element_providers)
        elif self.kind == "math":
            self.script_officeBrowse(gesture)

    def _read_base_row(self, focus, window):
        row, column = focus.rowNumber, focus.columnNumber
        self._submit_view(lambda office: self.base.read_row(office, window, row, column), self._show_text)

    @script(description=_("Read the note on the current Calc cell"), category=CATEGORY, gesture="kb:NVDA+alt+c")
    def script_officeNote(self, gesture):
        window, repeat = self.window, getLastScriptRepeatCount() > 0

        def report(note):
            if note and repeat:
                ui.browseableMessage(note, title=_("Cell note"))
            else:
                ui.message(note or _("No note in this cell."))

        self._submit_view(lambda office: self.calc.note(self._current_document(office, "calc", window), window), report)

    def _set_calc_header(self, axis):
        window, clear = self.window, getLastScriptRepeatCount() > 0
        self._submit_view(
            lambda office: self.calc.set_header(self._current_document(office, "calc", window), window, axis, clear),
            self._speak,
        )

    @script(description=_("Set or clear Calc column headers"), category=CATEGORY, gesture="kb:NVDA+shift+c")
    def script_officeColumnHeader(self, gesture):
        self._set_calc_header("column")

    @script(description=_("Set or clear Calc row headers"), category=CATEGORY, gesture="kb:NVDA+shift+r")
    def script_officeRowHeader(self, gesture):
        self._set_calc_header("row")

    def _grid_move(self, gesture):
        column, row = DIRECTIONS[gesture.mainKeyName]
        window = self.window
        if self.kind == "calc":
            self._submit_view(
                lambda office: self.calc.move(self._current_document(office, "calc", window), window, column, row),
                self._speak,
            )
        elif self.base.active(window):
            self._submit_view(lambda office: self.base.move(office, window, column, row), self._speak)
        else:
            KeyboardInputGesture.fromName(gesture.mainKeyName).send()

    @script(
        description=_("Move one cell in a LibreOffice grid"),
        category=CATEGORY,
        gestures=[f"kb:control+alt+{direction}" for direction in DIRECTIONS],
    )
    def script_officeTableMove(self, gesture):
        self._grid_move(gesture)

    @script(gestures=[f"kb:{direction}" for direction in DIRECTIONS])
    def script_officeArrow(self, gesture):
        if self.in_show:
            self.script_officeSlideMove(gesture)
        else:
            self._grid_move(gesture)

    @script(gestures=["kb:pageUp", "kb:pageDown", "kb:space", "kb:enter", "kb:home", "kb:end"])
    def script_officeSlideMove(self, gesture):
        gesture.send()
        self._schedule_slide_report(150)

    def _schedule_slide_report(self, delay):
        self._slide_read = object()
        core.callLater(delay, self._report_slide, self._slide_read)

    def _report_slide(self, request):
        def current():
            return self.in_show and self._slide_read is request

        if current():
            self._submit_view(
                lambda office: self.slides.read(self._current_document(office, "impress")),
                self._speak, current=current, quiet=True,
            )

    @script(description=_("Switch between slide content and speaker notes"), category=CATEGORY, gesture="kb:control+shift+s")
    def script_officeSpeakerNotes(self, gesture):
        self._slide_read = None
        self._submit_view(
            lambda office: self.slides.toggle(self._current_document(office, "impress")),
            self._speak_messages,
        )
