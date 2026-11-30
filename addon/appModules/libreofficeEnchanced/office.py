"""Access the model of the open LibreOffice document through UNO."""

from dataclasses import dataclass
from queue import Queue
from threading import Thread

import queueHandler
from comtypes import COMError, CoInitialize, CoUninitialize
from comtypes.client import CreateObject
from logHandler import log

from .portable import PortableTransportError, PortableUno, is_registered, process_launch_info


SERVICES = {
    "writer": "com.sun.star.text.TextDocument",
    "calc": "com.sun.star.sheet.SpreadsheetDocument",
    "impress": "com.sun.star.presentation.PresentationDocument",
    "draw": "com.sun.star.drawing.DrawingDocument",
    "base": "com.sun.star.sdb.OfficeDatabaseDocument",
    "math": "com.sun.star.formula.FormulaProperties",
}

OFFICE_ERRORS = (COMError, AttributeError, LookupError, OSError, TypeError, ValueError)


def enumerate_uno(enumeration):
    while enumeration.hasMoreElements():
        yield enumeration.nextElement()


def indexed(collection):
    for index in range(collection.getCount()):
        yield collection.getByIndex(index)


def property_value(obj, name, default=None):
    try:
        return obj.getPropertyValue(name)
    except OFFICE_ERRORS:
        return default


@dataclass(frozen=True)
class OfficeDocument:
    model: object
    controller: object
    kind: str


class OfficeConnection:
    prefer_private_bridge = True

    def __init__(self, process_id):
        self.process_id = process_id
        self.manager = None
        self.desktop = None
        self.bridge = None
        self.elements = None

    def close(self):
        self.elements = None
        self.desktop = self.manager = None
        if self.bridge is not None:
            self.bridge.close()
            self.bridge = None

    def _connect(self):
        executable, profile_args, only_instance = process_launch_info(self.process_id)
        prefer_bridge = self.prefer_private_bridge and executable.with_name("python.exe").is_file()
        if not prefer_bridge and only_instance and not profile_args and is_registered(executable):
            try:
                self.manager = CreateObject("com.sun.star.ServiceManager", dynamic=True)
                self.desktop = self.manager.createInstance("com.sun.star.frame.Desktop")
            except COMError:
                self.close()
            else:
                log.debug("Opened a COM connection to LibreOffice PID %d", self.process_id)
                return

        bridge = PortableUno(self.process_id, executable, profile_args)
        self.desktop = bridge.desktop()
        self.bridge = bridge
        log.debug("Opened a private UNO connection to LibreOffice PID %d", self.process_id)

    def component(self):
        try:
            if self.bridge is not None and self.bridge.closed:
                self.close()
            if self.desktop is None:
                self._connect()
            model = self.desktop.getCurrentComponent()
            if not model:
                raise LookupError("No open LibreOffice document")
            return model
        except (COMError, PortableTransportError):
            self.close()
            raise

    def current(self):
        model = self.component()
        kind = next((kind for kind, service in SERVICES.items() if model.supportsService(service)), None)
        if kind is None:
            raise LookupError("Unsupported LibreOffice view")
        return OfficeDocument(model, model.getCurrentController(), kind)


class OfficeWorker:
    """Run UNO operations on a thread that owns its COM and UNO objects."""

    def __init__(self, process_id, connection_type=OfficeConnection):
        self._process_id = process_id
        self._connection_type = connection_type
        self._requests = Queue()
        self._thread = None
        self._closed = False

    def submit(self, action, is_current, completed=None):
        if self._closed:
            return
        if self._thread is None or not self._thread.is_alive():
            try:
                thread = Thread(target=self._run, daemon=True, name="LibreOffice UNO")
                thread.start()
            except Exception:
                log.exception("Could not start the LibreOffice worker")
                self._complete(is_current, completed, None)
                return
            self._thread = thread
        self._requests.put((action, is_current, completed))

    def close(self):
        self._closed = True
        if self._thread is not None:
            self._requests.put(None)

    def _complete(self, is_current, completed, result):
        if completed is None or self._closed:
            return
        try:
            if is_current():
                def deliver(value):
                    if not self._closed and is_current():
                        completed(value)

                queueHandler.queueFunction(queueHandler.eventQueue, deliver, result)
        except Exception:
            log.exception("Could not deliver the LibreOffice operation result")

    def _run(self):
        initialized = False
        office = None
        try:
            while True:
                request = self._requests.get()
                if request is None or self._closed:
                    break
                action, is_current, completed = request
                result = None
                try:
                    if not is_current():
                        continue
                    if not initialized:
                        CoInitialize()
                        initialized = True
                    if office is None:
                        office = self._connection_type(self._process_id)
                    result = action(office)
                except OFFICE_ERRORS:
                    log.debugWarning("Could not complete the LibreOffice operation", exc_info=True)
                except Exception:
                    log.exception("Unexpected error in a LibreOffice background operation")
                self._complete(is_current, completed, result)
        finally:
            try:
                if office is not None:
                    office.close()
            finally:
                if initialized:
                    CoUninitialize()
