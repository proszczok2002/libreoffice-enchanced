"""LibreOffice-specific commands layered over NVDA's built-in app module."""

import re

import api
import controlTypes
import core
import treeInterceptorHandler
import ui
import winUser
from appModules.soffice import AppModule as SofficeAppModule, SymphonyDocument, SymphonyText
from logHandler import log
from scriptHandler import getLastScriptRepeatCount, script

from .calc import CalcAccess
from .draw import SlideSpeech, page_elements, read_pages, slide_show
from .grid import GridAccess
from .localization import translate as _
from .office import OFFICE_ERRORS, OfficeConnection, OfficeWorker, property_value
from .writerModel import WriterBrowseMode, WriterEditingText, WriterOfficeConnection


CATEGORY = "libreoffice enchanced"
TITLE_KIND = re.compile(r"LibreOffice (Writer|Calc|Impress|Draw|Base|Math)\b", re.IGNORECASE)
FRAME_CLASSES = ("SALFRAME", "SALSUBFRAME", "SALTMPSUBFRAME")
GRID_ROLES = (controlTypes.Role.TABLECELL, controlTypes.Role.TABLEROWHEADER, controlTypes.Role.TABLECOLUMNHEADER)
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
        self.office = OfficeConnection(self.processID)
        self.office_background = OfficeWorker(self.processID)
        self.writer_worker = OfficeWorker(self.processID, WriterOfficeConnection)
        self._prepared_writer = None
        self._writer_cache_key = None
        self._slide_probe = None
        self.calc = CalcAccess()
        self.base = GridAccess(self.office)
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
        try:
            self.office.close()
        finally:
            super().terminate()

    def chooseNVDAObjectOverlayClasses(self, obj, clsList):
        super().chooseNVDAObjectOverlayClasses(obj, clsList)
        if obj.role in (controlTypes.Role.PARAGRAPH, controlTypes.Role.HEADING) and any(
            issubclass(cls, SymphonyText) for cls in clsList
        ):
            clsList.insert(0, WriterEditingText)

    def event_NVDAObject_init(self, obj):
        super().event_NVDAObject_init(obj)
        if is_writer_document(obj):
            obj.treeInterceptorClass = WriterBrowseMode

    def event_gainFocus(self, obj, nextHandler):
        was_impress = self.kind == "impress" or self.in_show
        self._slide_probe = None
        self.window = obj.windowHandle
        self.kind = None
        self.writer_root = None
        self.in_show = False
        self.is_grid = False
        if obj.windowClassName in FRAME_CLASSES:
            self.kind = window_kind(self.window)
            if self.kind in (None, "writer"):
                self.writer_root = next(
                    (candidate for candidate in (*api.getFocusAncestors(), obj)
                     if candidate.windowHandle == self.window and is_writer_document(candidate)),
                    None,
                )
                if self.writer_root is not None:
                    self.kind = "writer"
            self.is_grid = obj.role in GRID_ROLES
            possible_show = not self.kind and obj.windowClassName in ("SALFRAME", "SALTMPSUBFRAME")
            if self.kind == "impress" or (was_impress and possible_show):
                try:
                    self.in_show = bool(slide_show(self.office.current()))
                    if self.in_show:
                        self.kind = "impress"
                        core.callLater(150, self._report_slide)
                except OFFICE_ERRORS:
                    self.in_show = False
            elif possible_show:
                # LibreOffice can briefly focus an untitled window while opening a file.
                self._slide_probe = object()
                core.callLater(150, self._check_unknown_frame, self._slide_probe, self.window)
            if not self.in_show and was_impress:
                self.slides.last_slide = None
                self.slides.notes = False
        nextHandler()
        self._prepare_writer()
        if self.kind == "calc" and self.is_grid and self.calc.headers:
            try:
                self.calc.announce_headers(self.office.current(), self.window)
            except OFFICE_ERRORS:
                log.debugWarning("Could not report the Calc header", exc_info=True)

    def writer_cache_key(self, root):
        return self._writer_cache_key if root is self._prepared_writer else None

    def invalidate_writer_preparation(self):
        if self._prepared_writer is not None:
            self._writer_cache_key = object()

    def _prepare_writer(self):
        root = self.writer_root
        if root is None or root is self._prepared_writer:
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

    def _check_unknown_frame(self, probe, window):
        def is_current():
            return self._slide_probe is probe

        def report(showing):
            focus = api.getFocusObject()
            if is_current() and showing and focus.appModule is self and focus.windowHandle == window:
                self.in_show = True
                self.kind = "impress"
                self._report_slide()

        focus = api.getFocusObject()
        if is_current() and focus.appModule is self and focus.windowHandle == window:
            self.office_background.submit(lambda office: bool(slide_show(office.current())), is_current, report)

    def getScript(self, gesture):
        bound = super().getScript(gesture)
        if bound is None:
            return None
        name = bound.__name__
        grid = self.kind in ("calc", "base") and self.is_grid
        if name == "script_readWriter":
            return bound if self.editing_writer(self.window) else None
        if name == "script_officeBrowse" and self.writer_root is not None:
            return bound
        if name in ("script_officeBrowse", "script_officeElements"):
            return bound if grid or self.kind in ("draw", "impress", "math") else None
        if name in ("script_officeColumnHeader", "script_officeRowHeader", "script_officeNote"):
            return bound if self.kind == "calc" and self.is_grid else None
        if name == "script_officeTableMove":
            return bound if grid else None
        if name == "script_officeArrow":
            reviewing = (
                self.kind == "calc" and self.calc.active_review(self.window)
                or self.kind == "base" and self.base.active(self.window)
            )
            return bound if self.in_show or (grid and reviewing) else None
        if name in ("script_officeSlideMove", "script_officeSpeakerNotes"):
            return bound if self.in_show else None
        return bound

    def _run(self, action):
        try:
            action()
        except OFFICE_ERRORS:
            log.debugWarning("Could not access the current LibreOffice view", exc_info=True)
            ui.message(_("Could not read this LibreOffice view."))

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

        def read():
            if self.kind == "base":
                self.base.toggle(api.getFocusObject())
                return
            document = self.office.current()
            if document.kind == "calc":
                ui.message(_("Focus mode") if self.calc.active_review(self.window) else _("Browse mode"))
                self.calc.toggle_review(document, self.window)
            elif document.kind in ("draw", "impress"):
                read_pages(document)
            elif document.kind == "math":
                formula = property_value(document.model, "Formula", "") or _("Empty formula")
                ui.browseableMessage(formula, title=_("Formula"))
        self._run(read)

    @script(description=_("Open the LibreOffice Elements List"), category=CATEGORY, gesture="kb:NVDA+f7")
    def script_officeElements(self, gesture):
        def elements():
            if self.kind == "base":
                self.base.read_row(api.getFocusObject())
                return
            document = self.office.current()
            if document.kind == "calc":
                self.calc.elements(document)
            elif document.kind in ("draw", "impress"):
                page_elements(document)
            elif document.kind == "math":
                self.script_officeBrowse(gesture)
        self._run(elements)

    @script(description=_("Read the note on the current Calc cell"), category=CATEGORY, gesture="kb:NVDA+alt+c")
    def script_officeNote(self, gesture):
        self._run(lambda: self.calc.report_note(self.office.current(), self.window, getLastScriptRepeatCount() > 0))

    @script(description=_("Set or clear Calc column headers"), category=CATEGORY, gesture="kb:NVDA+shift+c")
    def script_officeColumnHeader(self, gesture):
        self._run(lambda: self.calc.set_header(self.office.current(), self.window, "column", getLastScriptRepeatCount() > 0))

    @script(description=_("Set or clear Calc row headers"), category=CATEGORY, gesture="kb:NVDA+shift+r")
    def script_officeRowHeader(self, gesture):
        self._run(lambda: self.calc.set_header(self.office.current(), self.window, "row", getLastScriptRepeatCount() > 0))

    def _grid_move(self, gesture):
        col, row = DIRECTIONS[gesture.mainKeyName]
        if self.kind == "calc":
            self.calc.move(self.office.current(), self.window, col, row)
        else:
            self.base.move(api.getFocusObject(), col, row, gesture.mainKeyName)

    @script(
        description=_("Move one cell in a LibreOffice grid"),
        category=CATEGORY,
        gestures=[f"kb:control+alt+{direction}" for direction in DIRECTIONS],
    )
    def script_officeTableMove(self, gesture):
        self._run(lambda: self._grid_move(gesture))

    @script(gestures=[f"kb:{direction}" for direction in DIRECTIONS])
    def script_officeArrow(self, gesture):
        if self.in_show:
            self.script_officeSlideMove(gesture)
        else:
            self._run(lambda: self._grid_move(gesture))

    @script(gestures=["kb:pageUp", "kb:pageDown", "kb:space", "kb:enter", "kb:home", "kb:end"])
    def script_officeSlideMove(self, gesture):
        gesture.send()
        core.callLater(150, self._report_slide)

    def _report_slide(self):
        if self.in_show and api.getFocusObject().appModule is self:
            self._run(lambda: self.slides.read(self.office.current()))

    @script(description=_("Switch between slide content and speaker notes"), category=CATEGORY, gesture="kb:control+shift+s")
    def script_officeSpeakerNotes(self, gesture):
        self._run(lambda: self.slides.toggle(self.office.current()))

