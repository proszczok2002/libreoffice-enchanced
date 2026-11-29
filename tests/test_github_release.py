"""Release selection and download checks without NVDA or a network."""

from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import call, patch
from urllib.error import HTTPError, URLError
from urllib.request import Request


SOURCE = Path(__file__).resolve().parents[1] / "addon/globalPlugins/libreofficeEnchanced/githubRelease.py"
spec = spec_from_file_location("githubRelease", SOURCE)
client = module_from_spec(spec)
sys.modules[spec.name] = client
spec.loader.exec_module(client)
SAMPLE = b"sample add-on bundle"


def release(version="1.0"):
    filename = f"libreoffice-enchanced-{version}.nvda-addon"
    tag = "v" + version
    return {
        "tag_name": tag,
        "draft": False,
        "prerelease": False,
        "body": "Release notes",
        "assets": [{
            "name": filename,
            "state": "uploaded",
            "size": len(SAMPLE),
            "digest": "sha256:" + sha256(SAMPLE).hexdigest(),
            "browser_download_url": f"{client.REPOSITORY_URL}/releases/download/{tag}/{filename}",
        }],
    }


class ReleaseSelectionTest(unittest.TestCase):
    def test_selects_only_the_correct_newer_package(self):
        data = release()
        data["assets"].append({"name": "libreoffice-enchanced-1.0.sha256"})
        update = client.select_update(data, "0.1.7")
        self.assertEqual(update.version, "1.0")
        self.assertEqual(update.notes, "Release notes")
        self.assertEqual(update.digest, sha256(SAMPLE).hexdigest())

    def test_orders_numeric_fields_and_equal_versions(self):
        self.assertIsNone(client.select_update(release("1.2"), "1.10"))
        self.assertIsNone(client.select_update(release("1.0.0"), "1.0"))
        self.assertEqual(client.select_update(release("1.10"), "1.2").version, "1.10")
        self.assertEqual(client.select_update(release("1.0.1"), "1.0").version, "1.0.1")

    def test_rejects_non_public_or_test_releases(self):
        for flag in ("draft", "prerelease"):
            with self.subTest(flag=flag):
                data = release()
                data[flag] = True
                with self.assertRaises(client.UpdateError):
                    client.select_update(data, "0.1.7")

    def test_rejects_invalid_version(self):
        for tag in ("v1.0-beta", "../1.0", "v1.0.0.0", None):
            with self.subTest(tag=tag):
                data = release()
                data["tag_name"] = tag
                with self.assertRaises(client.UpdateError):
                    client.select_update(data, "0.1.7")

    def test_rejects_missing_or_ambiguous_download(self):
        for packaging in ([], [{"name": "wrong-addon.nvda-addon"}], release()["assets"] * 2):
            with self.subTest(packaging=packaging):
                data = release()
                data["assets"] = packaging
                with self.assertRaises(client.UpdateError):
                    client.select_update(data, "0.1.7")

    def test_validates_asset_url_state_size_and_digest(self):
        for field, value in {
            "browser_download_url": "https://github.com/other/repo/releases/download/v1.0/libreoffice-enchanced-1.0.nvda-addon",
            "state": "new",
            "size": client.PACKAGE_LIMIT + 1,
            "digest": "sha256:bad",
        }.items():
            with self.subTest(field=field):
                data = release()
                data["assets"][0][field] = value
                with self.assertRaises(client.UpdateError):
                    client.select_update(data, "0.1.7")

    def test_uses_the_public_latest_release_endpoint(self):
        with patch.object(client, "_open", return_value=BytesIO(json.dumps(release()).encode())) as opened:
            update = client.latest_update("0.1.7")
        opened.assert_called_once_with(client.LATEST_RELEASE_URL, metadata=True)
        self.assertEqual(update.version, "1.0")

    def test_rejects_oversized_metadata(self):
        with patch.object(client, "_open", return_value=BytesIO(b"x" * (client.METADATA_LIMIT + 1))):
            with self.assertRaises(client.UpdateError):
                client.latest_update("0.1.7")


class ReleasePageFallbackTest(unittest.TestCase):
    tag_url = f"{client.RELEASE_TAG_PREFIX}v1.0"
    assets = f"{client.REPOSITORY_URL}/releases/download/v1.0/"
    checksum = (sha256(SAMPLE).hexdigest() + "  libreoffice-enchanced-1.0.nvda-addon\n").encode()

    def setUp(self):
        retry = patch.object(client, "_rest_retry_until", 0.0)
        retry.start()
        self.addCleanup(retry.stop)

    @staticmethod
    def http_error(code, headers=None):
        return HTTPError(client.LATEST_RELEASE_URL, code, "", headers or {}, BytesIO())

    def page(self, final_url=None):
        response = BytesIO(b"Unused HTML")
        response.geturl = lambda: final_url or self.tag_url
        return response

    def test_uses_tag_checksum_when_api_has_quota_or_transport_errors(self):
        for error in (self.http_error(403), self.http_error(429), self.http_error(503),
                      URLError("API host is unavailable"), TimeoutError()):
            client._rest_retry_until = 0.0
            with self.subTest(error=error), patch.object(
                client, "_open", side_effect=[error, self.page(), BytesIO(self.checksum)],
            ) as opened:
                update = client.latest_update("0.1.7")
                self.assertEqual(update, client.Update(
                    "1.0", self.assets + "libreoffice-enchanced-1.0.nvda-addon",
                    None, sha256(SAMPLE).hexdigest(), "",
                ))
                self.assertEqual(opened.call_args_list, [
                    call(client.LATEST_RELEASE_URL, metadata=True), call(client.LATEST_RELEASE_PAGE),
                    call(self.assets + "libreoffice-enchanced-1.0.sha256"),
                ])

    def test_no_checksum_request_when_up_to_date(self):
        with patch.object(client, "_open", side_effect=[self.http_error(403), self.page()]) as opened:
            self.assertIsNone(client.latest_update("1.0"))
        self.assertEqual(opened.call_count, 2)

    def test_does_not_fallback_on_invalid_metadata_or_nonretryable_status(self):
        invalid = release()
        invalid["prerelease"] = True
        for response, expected in (
            (BytesIO(b"{bad json"), json.JSONDecodeError),
            (BytesIO(json.dumps(invalid).encode()), client.UpdateError),
            (self.http_error(404), HTTPError),
        ):
            with self.subTest(response=response), patch.object(client, "_open", side_effect=[response]) as opened:
                with self.assertRaises(expected):
                    client.latest_update("0.1.7")
                opened.assert_called_once_with(client.LATEST_RELEASE_URL, metadata=True)

    def test_skips_rest_until_github_allows_another_request(self):
        headers = {"Retry-After": "90", "X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1120"}
        clock = 50
        with (
            patch.object(client, "time", return_value=1000),
            patch.object(client, "monotonic", side_effect=lambda: clock),
            patch.object(client, "_open", side_effect=[
                self.http_error(429, headers), self.page(), self.page(), BytesIO(json.dumps(release()).encode()),
            ]) as opened,
        ):
            self.assertIsNone(client.latest_update("1.0"))
            clock = 169
            self.assertIsNone(client.latest_update("1.0"))
            clock = 170
            self.assertIsNone(client.latest_update("1.0"))
        self.assertEqual(opened.call_args_list, [
            call(client.LATEST_RELEASE_URL, metadata=True), call(client.LATEST_RELEASE_PAGE),
            call(client.LATEST_RELEASE_PAGE), call(client.LATEST_RELEASE_URL, metadata=True),
        ])

    def test_handles_missing_or_invalid_retry_headers(self):
        with patch.object(client, "time", return_value=1000):
            self.assertEqual(client._rate_limit_delay(None), 60)
            self.assertEqual(client._rate_limit_delay({"Retry-After": "later"}), 60)
            self.assertEqual(client._rate_limit_delay({"Retry-After": "180"}), 180)

    def test_rejects_unexpected_page_destination_or_tag(self):
        for address in (
            client.LATEST_RELEASE_PAGE,
            "https://github.com/other/repo/releases/tag/v1.0",
            self.tag_url.replace("https://", "http://"),
            self.tag_url + "-rc1",
            self.tag_url + "?download",
            self.tag_url + "/extra",
        ):
            client._rest_retry_until = 0.0
            with self.subTest(address=address), patch.object(
                client, "_open", side_effect=[self.http_error(429), self.page(address)],
            ) as opened:
                with self.assertRaises(client.UpdateError):
                    client.latest_update("0.1.7")
                self.assertEqual(opened.call_count, 2)

    def test_rejects_wrong_or_oversized_checksum(self):
        for invalid in (
            self.checksum.replace(b"1.0.nvda-addon", b"1.1.nvda-addon"),
            b"?" + self.checksum[1:],
            self.checksum * 2,
            self.checksum + b" " * client.CHECKSUM_LIMIT,
        ):
            client._rest_retry_until = 0.0
            with self.subTest(invalid=invalid), patch.object(
                client, "_open", side_effect=[self.http_error(403), self.page(), BytesIO(invalid)],
            ):
                with self.assertRaises(client.UpdateError):
                    client.latest_update("0.1.7")


class DownloadTest(unittest.TestCase):
    def test_verified_download(self):
        update = client.select_update(release(), "0.1.7")
        with patch.object(client, "_open", return_value=BytesIO(SAMPLE)) as opened:
            self.assertEqual(client.download_update(update), SAMPLE)
        opened.assert_called_once_with(update.url)

    def test_rejects_truncated_overlong_and_modified_downloads(self):
        update = client.select_update(release(), "0.1.7")
        for data in (SAMPLE[:-1], SAMPLE + b"x", b"x" * len(SAMPLE)):
            with self.subTest(data=data):
                with patch.object(client, "_open", return_value=BytesIO(data)):
                    with self.assertRaises(client.UpdateError):
                        client.download_update(update)

    def test_fallback_download_checks_hash_and_bounds_unknown_size(self):
        update = client.Update("1.0", "https://github.com/download", None, sha256(SAMPLE).hexdigest(), "")
        with patch.object(client, "PACKAGE_LIMIT", len(SAMPLE)):
            with patch.object(client, "_open", return_value=BytesIO(SAMPLE)):
                self.assertEqual(client.download_update(update), SAMPLE)
            for data in (b"", SAMPLE[:-1], b"x" * len(SAMPLE), SAMPLE + b"x"):
                with self.subTest(data=data), patch.object(client, "_open", return_value=BytesIO(data)):
                    with self.assertRaises(client.UpdateError):
                        client.download_update(update)

    def test_accepts_github_cdn_redirect_and_keeps_https(self):
        handler = client.GitHubRedirects()
        original = Request(client.REPOSITORY_URL)
        cdn = "https://release-assets.githubusercontent.com/github-production-release-asset/example"
        self.assertEqual(handler.redirect_request(original, None, 302, "Found", {}, cdn).full_url, cdn)
        for rejected in ("http://github.com/file", "https://github.com.example.net/file", "https://example.net/file"):
            with self.subTest(url=rejected):
                with self.assertRaises(client.UpdateError):
                    handler.redirect_request(original, None, 302, "Found", {}, rejected)


if __name__ == "__main__":
    unittest.main()
