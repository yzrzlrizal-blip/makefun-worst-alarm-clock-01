#!/usr/bin/env python3
"""Write the committed entry image to the grader output directory.

The image is a caption-free cartoon: a huge, impossibly sleepy orange
cat sprawled asleep on top of a small, panicking twin-bell alarm clock
that is tickling it with a feather and waving a white surrender flag.
This program validates the committed PNG against the bounty gate
(whole PNG, at most 1 MiB, at most 1024 by 1024 pixels) and then
copies it byte for byte to ``entry.png`` in the output directory.
"""

import os
import struct
import tempfile
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576
MAX_SIDE = 1024


def check_png(data: bytes) -> None:
    """Raise ValueError unless data is a PNG inside the bounty gate."""
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("entry.png is not a PNG file")
    if len(data) > MAX_BYTES:
        raise ValueError("entry.png is larger than 1 MiB")
    # The first chunk after the signature is IHDR: length, type, then
    # width and height as big-endian 32-bit integers.
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise ValueError("entry.png has no IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if width == 0 or height == 0 or width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError("entry.png dimensions are outside the gate")


def main() -> None:
    source = Path(__file__).resolve().parent / "entry.png"
    data = source.read_bytes()
    check_png(data)

    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_dir.mkdir(parents=True, exist_ok=True)

    # Write to a plainly named temp file in the output directory and
    # rename it into place, so the grader never sees a partial image.
    # The output directory itself is never chmod'ed, renamed or
    # removed: in the grader it is a mount owned by another user.
    fd, tmp_name = tempfile.mkstemp(prefix="entry-", dir=output_dir)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.chmod(tmp_name, 0o644)
        os.replace(tmp_name, output_dir / "entry.png")
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


if __name__ == "__main__":
    main()
