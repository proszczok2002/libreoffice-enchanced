"""Run UNO with the Python shipped alongside the active LibreOffice process.

Only the parent NVDA process uses this worker's stdin and stdout. The UNO
endpoint is protected before LibreOffice creates its instance of the pipe.
"""

import ctypes
from ctypes import wintypes
from contextlib import contextmanager
from itertools import count
import json
import os
import subprocess
import sys
import time
from uuid import uuid4


def win_api(library, name, result, *arguments):
    function = getattr(library, name)
    function.restype = result
    function.argtypes = arguments
    return function


class SecurityAttributes(ctypes.Structure):
    _fields_ = [
        ("length", wintypes.DWORD),
        ("descriptor", ctypes.c_void_p),
        ("inherit", wintypes.BOOL),
    ]


kernel = ctypes.WinDLL("kernel32", use_last_error=True)
security = ctypes.WinDLL("advapi32", use_last_error=True)
handle = wintypes.HANDLE
dword = wintypes.DWORD
pointer = ctypes.c_void_p
invalid_handle = pointer(-1).value
close_handle = win_api(kernel, "CloseHandle", wintypes.BOOL, handle)
open_process = win_api(kernel, "OpenProcess", handle, dword, wintypes.BOOL, dword)
wait_for_object = win_api(kernel, "WaitForSingleObject", dword, handle, dword)
local_free = win_api(kernel, "LocalFree", pointer, pointer)
convert_descriptor = win_api(
    security, "ConvertStringSecurityDescriptorToSecurityDescriptorW", wintypes.BOOL,
    wintypes.LPCWSTR, dword, ctypes.POINTER(pointer), pointer,
)
create_pipe = win_api(
    kernel, "CreateNamedPipeW", handle, wintypes.LPCWSTR, dword, dword, dword,
    dword, dword, dword, ctypes.POINTER(SecurityAttributes),
)
pipe_state = win_api(
    kernel, "GetNamedPipeHandleStateW", wintypes.BOOL, handle, pointer,
    ctypes.POINTER(dword), pointer, pointer, pointer, dword,
)
window_owner = win_api(
    ctypes.WinDLL("user32", use_last_error=True), "GetWindowThreadProcessId", dword,
    wintypes.HWND, ctypes.POINTER(dword),
)
current_process = win_api(kernel, "GetCurrentProcess", handle)
open_token = win_api(
    security, "OpenProcessToken", wintypes.BOOL, handle, dword, ctypes.POINTER(handle),
)
token_info = win_api(
    security, "GetTokenInformation", wintypes.BOOL,
    handle, dword, pointer, dword, ctypes.POINTER(dword),
)
format_sid = win_api(
    security, "ConvertSidToStringSidW", wintypes.BOOL,
    pointer, ctypes.POINTER(wintypes.LPWSTR),
)


@contextmanager
def owned_handle(value):
    if not value or value == invalid_handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield value
    finally:
        close_handle(value)


def current_user_sid():
    token = handle()
    if not open_token(current_process(), 0x0008, ctypes.byref(token)):  # TOKEN_QUERY
        raise ctypes.WinError(ctypes.get_last_error())
    with owned_handle(token):
        length = dword()
        token_info(token, 1, None, 0, ctypes.byref(length))  # TokenUser
        info = ctypes.create_string_buffer(length.value)
        if not token_info(token, 1, info, length, ctypes.byref(length)):
            raise ctypes.WinError(ctypes.get_last_error())
        sid = ctypes.cast(info, ctypes.POINTER(pointer)).contents
        result = wintypes.LPWSTR()
        if not format_sid(sid, ctypes.byref(result)):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return result.value
        finally:
            local_free(result)


def reserve_pipe(path):
    # Windows shares the first instance's DACL across instances of this name.
    # Only the creating owner has access and network logons are denied.
    descriptor = pointer()
    if not convert_descriptor("D:P(D;;GA;;;NU)(A;;GA;;;OW)", 1, ctypes.byref(descriptor), None):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        attributes = SecurityAttributes(ctypes.sizeof(SecurityAttributes), descriptor, False)
        return create_pipe(
            path,
            0x40000000 | 0x00080000 | 3,  # OVERLAPPED, FIRST_PIPE_INSTANCE, DUPLEX
            4 | 2,  # TYPE_MESSAGE, READMODE_MESSAGE
            255, 4096, 4096, 0, ctypes.byref(attributes),
        )
    finally:
        local_free(descriptor)


def office_command(program, profile_args, option):
    # The existing instance processes the option. If it has exited since
    # discovery, the loader must exit after initialization without an open window.
    subprocess.run(
        [os.path.join(program, "soffice.exe"), *profile_args, "--nologo", "--nodefault",
         "--terminate_after_init", option],
        cwd=program, check=True, timeout=4, creationflags=subprocess.CREATE_NO_WINDOW,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def wait_for_acceptor(guard, process):
    instances = dword()
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline and wait_for_object(process, 0) == 258:  # WAIT_TIMEOUT
        if not pipe_state(guard, None, ctypes.byref(instances), None, None, None, 0):
            raise ctypes.WinError(ctypes.get_last_error())
        if instances.value == 2:
            return
        time.sleep(0.025)
    raise OSError("The LibreOffice process did not open its UNO pipe")


def verify_desktop(desktop, pid, system_win32):
    frame = desktop.getCurrentFrame()
    if frame is None:
        raise LookupError("There is no active LibreOffice window")
    window = frame.getContainerWindow().getWindowHandle((), system_win32)
    owner = dword()
    if not window or not window_owner(window, ctypes.byref(owner)) or owner.value != pid:
        raise LookupError("The UNO desktop belongs to a different LibreOffice process")


@contextmanager
def office_desktop(pid, program, profile_args):
    import uno

    name = "nvda_libreoffice_" + uuid4().hex
    path = r"\\.\pipe\OSL_PIPE_" + current_user_sid() + "_" + name
    endpoint = "pipe,name=" + name + ";urp;"
    accept = endpoint + "StarOffice.ServiceManager"
    context = uno.getComponentContext()
    resolver = context.getServiceManager().createInstanceWithContext(
        "com.sun.star.bridge.UnoUrlResolver", context,
    )
    with owned_handle(open_process(0x00100000, False, pid)) as process:  # SYNCHRONIZE
        requested = False
        try:
            with owned_handle(reserve_pipe(path)) as guard:
                requested = True
                office_command(program, profile_args, "--accept=" + accept)
                wait_for_acceptor(guard, process)
            remote = resolver.resolve("uno:" + endpoint + "StarOffice.ComponentContext")
            desktop = remote.getServiceManager().createInstanceWithContext(
                "com.sun.star.frame.Desktop", remote,
            )
            verify_desktop(desktop, pid, uno.getConstantByName("com.sun.star.lang.SystemDependent.SYSTEM_WIN32"))
            yield desktop
        finally:
            if requested and wait_for_object(process, 0) == 258:
                try:
                    office_command(program, profile_args, "--unaccept=" + accept)
                except (OSError, subprocess.SubprocessError):
                    # The office may exit between checking the handle and forwarding the option.
                    pass


UNO_ENUMS = {
    "com.sun.star.beans.PropertyState": ("DIRECT_VALUE", "DEFAULT_VALUE", "AMBIGUOUS_VALUE"),
    "com.sun.star.awt.FontSlant": (
        "NONE", "OBLIQUE", "ITALIC", "DONTKNOW", "REVERSE_OBLIQUE", "REVERSE_ITALIC",
    ),
}

UNO_STRUCT_FIELDS = {
    "com.sun.star.table.CellAddress": ("Column", "Row", "Sheet"),
    "com.sun.star.table.CellRangeAddress": (
        "StartColumn", "StartRow", "EndColumn", "EndRow", "Sheet",
    ),
    "com.sun.star.text.TableColumnSeparator": ("Position", "IsVisible"),
}


def send(response):
    sys.stdout.buffer.write(json.dumps(response).encode("ascii") + b"\n")
    sys.stdout.buffer.flush()


def send_error(error):
    name = type(error).__name__.rsplit(".", 1)[-1]
    send({"error": [name, str(error)]})


def serve(desktop):
    from uno import Enum

    objects = {0: desktop}
    references = count(1)

    def pack(value):
        if isinstance(value, (tuple, list)):
            return [pack(item) for item in value]
        if value is None or isinstance(value, (bool, int, float, str)):
            return value
        if isinstance(value, Enum):
            choices = UNO_ENUMS.get(value.typeName)
            return choices.index(value.value) if choices else value.value
        fields = UNO_STRUCT_FIELDS.get(type(value).__name__)
        if fields:
            return {"fields": {name: pack(getattr(value, name)) for name in fields}}
        reference = next(references)
        objects[reference] = value
        return {"reference": reference}

    def unpack(value):
        if isinstance(value, dict):
            return objects[value["reference"]]
        if isinstance(value, list):
            return tuple(unpack(item) for item in value)
        return value

    send({"value": {"reference": 0}})
    for line in sys.stdin.buffer:
        try:
            request = json.loads(line.decode("ascii"))
            for reference in request["released"]:
                objects.pop(reference, None)
            target = objects[request["target"]]
            args = unpack(request["args"])
            method = request["method"]
            result = getattr(target, method)(*args)
            send({"value": pack(result)})
        except Exception as error:
            send_error(error)


if __name__ == "__main__":
    try:
        pid, program, *profile_args = sys.argv[1:]
        with office_desktop(int(pid), program, profile_args) as desktop:
            serve(desktop)
    except (BrokenPipeError, EOFError):
        pass
    except Exception as error:
        send_error(error)
