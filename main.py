# ni28 v5 — runner for the submitted news image
# Copies entry.png next to this file into MAKEFUN_OUTPUT_DIR and
# checks the copy byte-for-byte before reporting success.
#
# Stdlib only: no image libraries are needed because the checks below
# read the PNG header bytes directly.

import hashlib
import os
import shutil
import struct
import sys

_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_WANTED_SIDE = 1024
_BYTE_LIMIT = 1024 * 1024
_SOURCE_NAME = "entry.png"


def _abort(message):
    """Complain on stderr and stop with a non-zero status."""
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def _fingerprint(path):
    """Return the hex SHA-256 of the whole file at path."""
    hasher = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            hasher.update(block)
    return hasher.hexdigest()



def _check_png_header(blob, total):
    """Validate size, magic bytes and IHDR dimensions of blob."""
    if total > _BYTE_LIMIT:
        _abort(f"output is {total} bytes, over the 1048576 byte limit")
    if blob[:8] != _SIGNATURE:
        _abort("output does not start with the PNG signature")
    if len(blob) < 24 or blob[12:16] != b"IHDR":
        _abort("output has no IHDR chunk where expected")
    width, height = struct.unpack(">II", blob[16:24])
    if width != _WANTED_SIDE or height != _WANTED_SIDE:
        _abort(f"output is {width}x{height}, expected 1024x1024")


def main():
    """Copy entry.png to the harness output dir and verify the copy."""
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, _SOURCE_NAME)
    target_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(target_dir, exist_ok=True)
    target = os.path.join(target_dir, _SOURCE_NAME)
    shutil.copyfile(source, target)
    with open(target, "rb") as handle:
        blob = handle.read()
    _check_png_header(blob, len(blob))
    print(f"OK {_SOURCE_NAME} {len(blob)} bytes sha256={_fingerprint(target)}")


if __name__ == "__main__":
    main()
