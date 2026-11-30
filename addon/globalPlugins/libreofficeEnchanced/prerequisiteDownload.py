"""Retrieve an official Visual C++ installer without running it."""

import ctypes
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


# https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist
INSTALLERS = {
    "x86": "https://aka.ms/vc14/vc_redist.x86.exe",
    "x64": "https://aka.ms/vc14/vc_redist.x64.exe",
    "arm64": "https://aka.ms/vc14/vc_redist.arm64.exe",
}
MICROSOFT_SERVERS = {
    "aka.ms",
    "download.microsoft.com",
    "download.visualstudio.microsoft.com",
}
PACKAGE_LIMIT = 64 * 1024 * 1024
DOWNLOAD_DEADLINE = 120
VERIFY_PATH_ENV = "LO_ENCHANCED_VERIFY_INSTALLER"
VERIFY_SCRIPT = """
$ErrorActionPreference = 'Stop'
$s = Get-AuthenticodeSignature -LiteralPath $env:LO_ENCHANCED_VERIFY_INSTALLER
if ($s.Status -ne [System.Management.Automation.SignatureStatus]::Valid -or !$s.SignerCertificate) {
    exit 1
}
$name = $s.SignerCertificate.GetNameInfo([Security.Cryptography.X509Certificates.X509NameType]::SimpleName, $false)
if ($name -cne 'Microsoft Corporation') {
    exit 1
}
exit 0
"""


class PrerequisiteDownloadError(RuntimeError):
    """The installer could not be downloaded or verified."""


def _trusted_address(address):
    parts = urlsplit(address)
    if parts.scheme != "https" or parts.netloc.casefold() not in MICROSOFT_SERVERS or parts.fragment:
        raise PrerequisiteDownloadError("Visual C++ download left the expected Microsoft HTTPS servers")
    return parts


class _MicrosoftRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        _trusted_address(newurl)
        return super().redirect_request(request, fp, code, msg, headers, newurl)


_opener = build_opener(_MicrosoftRedirect())


def _get_powershell():
    path = ctypes.create_unicode_buffer(32768)
    length = ctypes.windll.kernel32.GetSystemDirectoryW(path, len(path))
    if not 0 < length < len(path):
        raise PrerequisiteDownloadError("Could not locate Windows PowerShell for signature verification")
    return Path(path.value, "WindowsPowerShell", "v1.0", "powershell.exe")


def _verify_signature(path):
    powershell = _get_powershell()
    environment = os.environ.copy()
    environment.update({
        VERIFY_PATH_ENV: str(path),
        "PSModulePath": str(powershell.parent / "Modules"),
    })
    result = subprocess.run(
        [str(powershell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", VERIFY_SCRIPT],
        env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW, timeout=60,
    )
    if result.returncode:
        raise PrerequisiteDownloadError("The download does not have a valid Microsoft installer signature")


def _download(address, path):
    request = Request(address, headers={"User-Agent": "libreoffice enchanced NVDA"})
    deadline = monotonic() + DOWNLOAD_DEADLINE
    with _opener.open(request, timeout=15) as response:
        final = _trusted_address(response.geturl())
        if response.status != 200 or final.path.rsplit("/", 1)[-1].casefold() != path.name.casefold():
            raise PrerequisiteDownloadError("Microsoft returned an unexpected installer")
        advertised = response.headers.get("Content-Length")
        expected = int(advertised) if advertised is not None else None
        if expected is not None and not 2 <= expected <= PACKAGE_LIMIT:
            raise PrerequisiteDownloadError("The advertised installer length is invalid")
        received = 0
        with path.open("xb") as output:
            if response.read(2) != b"MZ":
                raise PrerequisiteDownloadError("The Microsoft response is not a Windows executable")
            output.write(b"MZ")
            received = 2
            while True:
                if monotonic() >= deadline:
                    raise PrerequisiteDownloadError("The installer download took too long")
                chunk = response.read(64 * 1024)
                if not chunk:
                    break
                received += len(chunk)
                if received > PACKAGE_LIMIT or (expected is not None and received > expected):
                    raise PrerequisiteDownloadError("The installer exceeded its expected size")
                output.write(chunk)
        if expected is not None and received != expected:
            raise PrerequisiteDownloadError("The installer download is incomplete")


def download_verified_installer(architecture, destination):
    """Return a Microsoft-signed installer in the requested directory."""
    address = INSTALLERS.get(architecture)
    if address is None:
        raise PrerequisiteDownloadError("Unknown Visual C++ architecture")
    directory = Path(destination).resolve()
    filename = _trusted_address(address).path.rsplit("/", 1)[-1]
    try:
        directory.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="vc-download-", dir=str(directory)) as temporary:
            staged = Path(temporary, filename)
            _download(address, staged)
            _verify_signature(staged)
            installer = directory / filename
            staged.replace(installer)
            return installer
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise PrerequisiteDownloadError("Could not download or verify the Microsoft installer") from error
