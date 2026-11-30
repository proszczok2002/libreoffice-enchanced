"""Build the local NVDA add-on with Python's standard library."""

import ast
import hashlib
import io
import json
import re
import struct
from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "addon"


def gettext_catalog(translations):
    translations = {"": "Content-Type: text/plain; charset=UTF-8\n", **translations}
    pairs = sorted((key.encode(), value.encode()) for key, value in translations.items())
    count = len(pairs)
    data_offset = 28 + 16 * count
    indices = io.BytesIO()
    data = io.BytesIO()
    for column in zip(*pairs):
        for value in column:
            indices.write(struct.pack("<2I", len(value), data_offset + data.tell()))
            data.write(value + b"\0")
    return struct.pack("<7I", 0x950412DE, 0, count, 28, 28 + count * 8, 0, 0) + indices.getvalue() + data.getvalue()


def write(archive, path, content):
    info = ZipInfo(path, date_time=(2026, 1, 1, 0, 0, 0))
    info.compress_type = ZIP_DEFLATED
    archive.writestr(info, content)


def main():
    manifest = (SOURCE / "manifest.ini").read_text(encoding="utf-8")
    name = re.search(r'^name = "([a-zA-Z0-9 _-]+)"$', manifest, re.MULTILINE)[1]
    version = re.search(r'^version = "([0-9]+\.[0-9]+(?:\.[0-9]+)?)"$', manifest, re.MULTILINE)[1]
    asset_name = name.lower().replace(" ", "-")
    destination = ROOT / "dist" / f"{asset_name}-{version}.nvda-addon"
    destination.parent.mkdir(exist_ok=True)
    output = io.BytesIO()
    with ZipFile(output, "w") as archive:
        write(archive, "COPYING.txt", (ROOT / "LICENSE").read_bytes())
        for file in sorted(SOURCE.rglob("*")):
            if file.suffix not in {".ini", ".py", ".html", ".txt"}:
                continue
            if file.suffix == ".py":
                # NVDA 2023.3 embeds Python 3.7.
                ast.parse(file.read_bytes(), filename=str(file), feature_version=(3, 7))
            write(archive, file.relative_to(SOURCE).as_posix(), file.read_bytes())
        for file in sorted((ROOT / "translations").glob("*.json")):
            catalog = gettext_catalog(json.loads(file.read_text(encoding="utf-8")))
            write(archive, f"locale/{file.stem}/LC_MESSAGES/nvda.mo", catalog)
    with ZipFile(output) as archive:
        assert archive.testzip() is None
    payload = output.getvalue()
    digest = hashlib.sha256(payload).hexdigest()
    checksum = destination.with_suffix(".sha256")
    if destination.exists() and destination.read_bytes() != payload:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        old = ROOT / "niepotrzebne" / "kompilacje" / stamp
        old.mkdir(parents=True)
        # Keep a recoverable copy until the new package has been fully written.
        (old / destination.name).write_bytes(destination.read_bytes())
        if checksum.exists():
            (old / checksum.name).write_bytes(checksum.read_bytes())
    temporary = destination.with_suffix(".tmp")
    temporary.write_bytes(payload)
    temporary.replace(destination)
    checksum.write_text(f"{digest}  {destination.name}\n", encoding="utf-8")
    print(destination)
    print(digest)


if __name__ == "__main__":
    main()
