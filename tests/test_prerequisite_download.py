"""Check the Visual C++ download boundaries without contacting Microsoft."""

from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.request import Request


module_path = Path(__file__).resolve().parents[1] / "addon/globalPlugins/libreofficeEnchanced/prerequisiteDownload.py"
spec = spec_from_file_location("prerequisite_download_test", module_path)
download = module_from_spec(spec)
spec.loader.exec_module(download)

INSTALLER = b"MZexample installer"
DOWNLOAD_URL = "https://download.visualstudio.microsoft.com/download/test/VC_redist.x64.exe"


class Response(BytesIO):
    status = 200

    def __init__(self, data=INSTALLER, url=DOWNLOAD_URL, length=None):
        super().__init__(data)
        self.url = url
        self.headers = {"Content-Length": str(len(data) if length is None else length)}

    def geturl(self):
        return self.url


class PrerequisiteDownloadTests(unittest.TestCase):
    def setUp(self):
        working = TemporaryDirectory()
        self.addCleanup(working.cleanup)
        self.directory = Path(working.name)
        self.installer = self.directory / "vc_redist.x64.exe"

    def test_uses_official_architecture_link_and_publishes_the_verified_file(self):
        def inspect(path):
            self.assertEqual(path.read_bytes(), INSTALLER)
            self.assertFalse(self.installer.exists())

        with patch.object(download._opener, "open", return_value=Response()) as request, patch.object(
            download, "_verify_signature", side_effect=inspect,
        ) as verify:
            file = download.download_verified_installer("x64", self.directory)

        self.assertEqual(request.call_args[0][0].full_url, download.INSTALLERS["x64"])
        verify.assert_called_once()
        self.assertEqual(file, self.installer)
        self.assertEqual(file.read_bytes(), INSTALLER)

    def test_rejects_redirect_to_http_and_unrelated_hosts(self):
        handler = download._MicrosoftRedirect()
        source = Request(download.INSTALLERS["x64"])
        for url in (
            "http://download.visualstudio.microsoft.com/VC_redist.x64.exe",
            "https://download.visualstudio.microsoft.com.example/VC_redist.x64.exe",
            "https://download.visualstudio.microsoft.com@example.com/VC_redist.x64.exe",
        ):
            with self.subTest(url=url), self.assertRaises(download.PrerequisiteDownloadError):
                handler.redirect_request(source, None, 302, "", {}, url)

    def test_never_replaces_the_previous_file_after_signature_failure(self):
        self.installer.write_bytes(b"previous")
        with patch.object(download._opener, "open", return_value=Response()), patch.object(
            download, "_verify_signature", side_effect=download.PrerequisiteDownloadError("bad signature"),
        ):
            with self.assertRaises(download.PrerequisiteDownloadError):
                download.download_verified_installer("x64", self.directory)
        self.assertEqual(list(self.directory.iterdir()), [self.installer])
        self.assertEqual(self.installer.read_bytes(), b"previous")

    def test_rejects_wrong_architecture_length_and_non_executable_response(self):
        for response in (
            Response(url=DOWNLOAD_URL.replace(".x64.exe", ".x86.exe")),
            Response(length=download.PACKAGE_LIMIT + 1),
            Response(length=len(INSTALLER) + 1),
            Response(data=b"<html>error"),
        ):
            with self.subTest(url=response.url, headers=response.headers), patch.object(
                download._opener, "open", return_value=response,
            ), patch.object(download, "_verify_signature") as verify:
                with self.assertRaises(download.PrerequisiteDownloadError):
                    download.download_verified_installer("x64", self.directory)
                verify.assert_not_called()
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_rejects_unknown_architecture_before_contacting_a_server(self):
        with patch.object(download._opener, "open") as request:
            with self.assertRaises(download.PrerequisiteDownloadError):
                download.download_verified_installer("other", self.directory)
            request.assert_not_called()
