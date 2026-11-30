"""Connect NVDA to an active LibreOffice process outside the Windows COM registration."""

import json
import os
from pathlib import Path
from queue import Empty, Queue
import re
import subprocess
from threading import Thread
from types import SimpleNamespace
import winreg

try:
    import psutil
except ModuleNotFoundError as error:
    if error.name != "psutil":
        raise
    psutil = None


def _process_details(pid):
    if psutil is None:
        from .windowsProcesses import process_details
        return process_details(pid)
    try:
        process = psutil.Process(pid)
        path = process.exe()
        argv = process.cmdline()
        peers = sum(
            (item.info["name"] or "").lower() == "soffice.bin"
            for item in psutil.process_iter(["name"])
        )
        return path, argv, peers
    except psutil.Error as error:
        raise OSError("Could not inspect the focused LibreOffice process") from error


def process_launch_info(pid):
    # Use the process behind NVDA's LibreOffice accessibility objects.
    image, argv, peers = _process_details(pid)
    path = Path(image)
    if not path.is_absolute() or path.name.lower() not in ("soffice.bin", "soffice.exe"):
        raise LookupError("The focused process is not a LibreOffice executable")
    bootstrap = ("-env:UserInstallation=", "-env:INIFILENAME=")
    profile_args = tuple(arg for arg in argv[1:] if arg.startswith(bootstrap))
    return path.with_name("soffice.exe"), profile_args, peers <= 1


def is_registered(executable):
    try:
        clsid = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, r"com.sun.star.ServiceManager\CLSID")
        registration = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, rf"CLSID\{clsid}\LocalServer32")
        # Some LibreOffice installers leave a path containing spaces unquoted.
        match = re.match(r'^\s*(?:"([^"]+)"|(.+?\.exe))(?=\s|$)', registration, re.IGNORECASE)
        return bool(match) and executable.samefile(os.path.expandvars(match[1] or match[2]))
    except OSError:
        return False


class PortableTransportError(OSError):
    pass


def read_responses(stdout, responses):
    try:
        with stdout:
            for line in stdout:
                responses.put(line)
    finally:
        responses.put(None)


class UnoObject:
    def __init__(self, bridge, reference):
        self._bridge = bridge
        self._reference = reference

    def __getattr__(self, method):
        if method.startswith("_"):
            raise AttributeError(method)
        return lambda *args: self._bridge.call(self._reference, method, *args)

    def __del__(self):
        if self._reference:
            self._bridge.released.append(self._reference)


class PortableUno:
    """Keep the bundled interpreter alive for the focused LibreOffice process."""

    def __init__(self, pid, executable, profile_args):
        program = executable.parent
        script = Path(__file__).with_name("portableWorker.py")
        environment = {key: value for key, value in os.environ.items() if not key.upper().startswith("PYTHON")}
        self.process = subprocess.Popen(
            [str(program / "python.exe"), "-B", "-s", str(script), str(pid), str(program), *profile_args],
            cwd=program, env=environment, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        self.responses = Queue()
        self.released = []
        self.closed = False
        Thread(
            target=read_responses, args=(self.process.stdout, self.responses),
            daemon=True, name="LibreOffice UNO replies",
        ).start()

    def desktop(self):
        try:
            return self._response(9)
        except Exception:
            self.close()
            raise

    def close(self):
        if not self.closed:
            self.closed = True
            self.process.stdin.close()

    def _pack(self, value):
        if isinstance(value, UnoObject):
            if value._bridge is not self:
                raise ValueError("Cannot use a UNO object from another process")
            return {"reference": value._reference}
        if isinstance(value, (tuple, list)):
            return [self._pack(item) for item in value]
        return value

    def _unpack(self, value):
        if isinstance(value, list):
            return tuple(self._unpack(item) for item in value)
        if isinstance(value, dict):
            if "reference" in value:
                return UnoObject(self, value["reference"])
            return SimpleNamespace(**{name: self._unpack(field) for name, field in value["fields"].items()})
        return value

    def _response(self, timeout):
        try:
            line = self.responses.get(timeout=timeout)
            if not line:
                raise EOFError("The LibreOffice UNO worker exited")
            reply = json.loads(line)
        except (Empty, EOFError, UnicodeError, ValueError) as error:
            self.close()
            raise PortableTransportError("The LibreOffice UNO worker did not respond") from error

        if "error" in reply:
            name, message = reply["error"]
            error_type = {
                "AttributeError": AttributeError,
                "IllegalArgumentException": ValueError,
                "IndexOutOfBoundsException": IndexError,
                "NoSuchElementException": LookupError,
                "UnknownPropertyException": AttributeError,
            }.get(name, OSError)
            raise error_type(message)
        return self._unpack(reply["value"])

    def call(self, target, method, *args):
        if self.closed:
            raise PortableTransportError("The LibreOffice UNO worker is closed")
        released, self.released = self.released, []
        request = {"target": target, "method": method, "args": self._pack(args), "released": released}
        try:
            self.process.stdin.write(json.dumps(request).encode("ascii") + b"\n")
            self.process.stdin.flush()
        except OSError as error:
            self.close()
            raise PortableTransportError("The LibreOffice UNO worker exited") from error
        return self._response(4)
