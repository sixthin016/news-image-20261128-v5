#!/usr/bin/env python3
"""Entry point for THE SATURDAY GLOBE v5 (news-image-20261128).

Copies the pre-rendered entry.png into the make.fun output directory
($MAKEFUN_OUTPUT_DIR, falling back to /output) and verifies it: PNG
magic bytes, IHDR width/height 1024x1024, and the 1 MiB size cap.
Standard library only — the grader runs this with nothing installed,
so this file must NOT import Pillow or tools/generate.py. The image
itself is rendered offline by tools/generate.py (Pillow, dev machine
only); main.py only copies + verifies the committed entry.png.
"""
import hashlib
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.png")
MAX_BYTES = 1024 * 1024


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    return 1


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if not os.path.isfile(SRC):
        return fail(f"entry.png not found at {SRC} — run tools/generate.py first")
    with open(SRC, "rb") as f:
        head = f.read(33)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return fail("entry.png is not a PNG (bad magic bytes)")
    if head[12:16] != b"IHDR":
        return fail("entry.png has no IHDR chunk where expected")
    width, height = struct.unpack(">II", head[16:24])
    if (width, height) != (1024, 1024):
        return fail(f"entry.png is {width}x{height}, expected 1024x1024")
    size = os.path.getsize(SRC)
    if size == 0:
        return fail("entry.png is empty")
    if size > MAX_BYTES:
        return fail(f"entry.png is {size} bytes, over the 1 MiB cap")
    with open(SRC, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(SRC, dst)
    print(f"OK: entry.png {width}x{height}, {size} bytes, sha256 {digest} -> {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
