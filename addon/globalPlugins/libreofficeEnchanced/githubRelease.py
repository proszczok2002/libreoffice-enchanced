"""Read and verify the latest public stable release on GitHub."""

from dataclasses import dataclass
from hashlib import sha256
from json import loads
import re
from time import monotonic, time
from typing import Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


REPOSITORY = "proszczok2002/libreoffice-enchanced"
REPOSITORY_URL = f"https://github.com/{REPOSITORY}"
LATEST_RELEASE_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
LATEST_RELEASE_PAGE = f"{REPOSITORY_URL}/releases/latest"
RELEASE_TAG_PREFIX = f"{REPOSITORY_URL}/releases/tag/"
ASSET_PREFIX = "libreoffice-enchanced"
VERSION = re.compile(r"[0-9]{1,6}\.[0-9]{1,6}(?:\.[0-9]{1,6})?")
METADATA_LIMIT = 1024 * 1024
CHECKSUM_LIMIT = 1024
CHECKSUM_LINE = re.compile(rb"([0-9a-fA-F]{64}) [ *]([^\s]+)\r?\n?")
PACKAGE_LIMIT = 50 * 1024 * 1024
GITHUB_HOSTS = frozenset({
    "api.github.com", "github.com", "release-assets.githubusercontent.com",
    "objects.githubusercontent.com",
})
_rest_retry_until = 0.0


class UpdateError(ValueError):
    """GitHub returned data that cannot be used for an update."""


@dataclass(frozen=True)
class Update:
    version: str
    url: str
    size: Optional[int]
    digest: str
    notes: str


def version_key(value):
    if not isinstance(value, str) or not VERSION.fullmatch(value):
        raise UpdateError("Invalid add-on version")
    parts = tuple(map(int, value.split(".")))
    return (*parts, 0) if len(parts) == 2 else parts


def select_update(release, current):
    if not isinstance(release, dict) or release.get("draft") is not False or release.get("prerelease") is not False:
        raise UpdateError("Expected a published stable release")
    tag = release.get("tag_name")
    if not isinstance(tag, str):
        raise UpdateError("Release has no version tag")
    version = tag[1:] if tag.startswith("v") else tag
    if version_key(version) <= version_key(current):
        return None

    assets = release.get("assets")
    if not isinstance(assets, list):
        raise UpdateError("Release has no asset list")
    filename = f"{ASSET_PREFIX}-{version}.nvda-addon"
    packages = [asset for asset in assets if isinstance(asset, dict) and asset.get("name") == filename]
    if len(packages) != 1 or packages[0].get("state") != "uploaded":
        raise UpdateError("Release has no single uploaded add-on package")

    package = packages[0]
    expected_url = f"{REPOSITORY_URL}/releases/download/{tag}/{filename}"
    if package.get("browser_download_url") != expected_url:
        raise UpdateError("The package URL does not belong to this release")
    size = package.get("size")
    if type(size) is not int or not 0 < size <= PACKAGE_LIMIT:
        raise UpdateError("Invalid package size")
    digest = package.get("digest")
    if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
        raise UpdateError("The release package has no SHA-256 digest")
    notes = release.get("body")
    return Update(version, expected_url, size, digest[7:].lower(), notes.strip() if isinstance(notes, str) else "")


class GitHubRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        address = urlsplit(newurl)
        if address.scheme != "https" or address.netloc.casefold() not in GITHUB_HOSTS:
            raise UpdateError("A download redirected outside GitHub HTTPS")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open(url, *, metadata=False):
    address = urlsplit(url)
    if address.scheme != "https" or address.netloc.casefold() not in GITHUB_HOSTS:
        raise UpdateError("Updates require GitHub HTTPS")
    headers = {"User-Agent": "libreoffice-enchanced-NVDA"}
    if metadata:
        headers["Accept"] = "application/vnd.github+json"
    return build_opener(GitHubRedirects()).open(Request(url, headers=headers), timeout=15 if metadata else 30)


def _latest_from_release_page(current):
    with _open(LATEST_RELEASE_PAGE) as response:
        page = response.geturl()
    if not page.startswith(RELEASE_TAG_PREFIX):
        raise UpdateError("The latest release page did not resolve to a tag in this repository")
    tag = page[len(RELEASE_TAG_PREFIX):]
    version = tag[1:] if tag.startswith("v") else tag
    if version_key(version) <= version_key(current):
        return None

    asset = f"{ASSET_PREFIX}-{version}"
    filename = f"{asset}.nvda-addon"
    assets = f"{REPOSITORY_URL}/releases/download/{tag}"
    with _open(f"{assets}/{asset}.sha256") as response:
        raw = response.read(CHECKSUM_LIMIT + 1)
    match = CHECKSUM_LINE.fullmatch(raw) if len(raw) <= CHECKSUM_LIMIT else None
    if match is None or match[2] != filename.encode("ascii"):
        raise UpdateError("The release checksum does not name the expected package")
    return Update(version, f"{assets}/{filename}", None, match[1].decode("ascii").lower(), "")


def _rate_limit_delay(headers):
    headers = headers or {}

    def header_number(name):
        try:
            return int(headers.get(name, "0"))
        except (ValueError, TypeError):
            return 0

    reset = header_number("X-RateLimit-Reset") - time() if headers.get("X-RateLimit-Remaining") == "0" else 0
    return max(60, header_number("Retry-After"), reset)


def latest_update(current):
    global _rest_retry_until
    if monotonic() < _rest_retry_until:
        return _latest_from_release_page(current)
    try:
        with _open(LATEST_RELEASE_URL, metadata=True) as response:
            payload = response.read(METADATA_LIMIT + 1)
    except HTTPError as error:
        error.close()
        if error.code in (403, 429):
            _rest_retry_until = monotonic() + _rate_limit_delay(error.headers)
        elif not 500 <= error.code < 600:
            raise
        return _latest_from_release_page(current)
    except (URLError, TimeoutError, ConnectionError):
        return _latest_from_release_page(current)
    if len(payload) > METADATA_LIMIT:
        raise UpdateError("Release metadata exceeds its size limit")
    return select_update(loads(payload), current)


def download_update(update):
    limit = PACKAGE_LIMIT if update.size is None else update.size
    with _open(update.url) as response:
        payload = response.read(limit + 1)
    if not payload or len(payload) > limit or (update.size is not None and len(payload) != limit):
        raise UpdateError("The package size does not match the release or exceeds the download limit")
    if sha256(payload).hexdigest() != update.digest:
        raise UpdateError("The package SHA-256 does not match the release")
    return payload
