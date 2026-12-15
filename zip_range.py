"""Read a pinned run of complete, deflated WAV entries in a split ZIP."""

import struct
import zlib
from pathlib import PurePosixPath

HEADER = struct.Struct("<4s5H3I2H")


def extract_range(archive, entries, dest):
    """The caller verifies the range SHA-256 first and all member hashes after."""
    remaining = set(entries)
    with archive.open("rb") as src:
        while raw := src.read(HEADER.size):
            if len(raw) != HEADER.size:
                raise ValueError("Incomplete ZIP header")
            sig, _, flags, method, _, _, crc, size, length, n, m = HEADER.unpack(raw)
            if sig != b"PK\x03\x04" or flags or method != 8 or m:
                raise ValueError("Unexpected ZIP entry")
            name = src.read(n).decode("ascii")
            if (
                name not in remaining
                or any(p in ("", ".", "..") for p in name.split("/"))
                or any(c in name for c in "\\:\x00")
                or PurePosixPath(name).suffix.lower() != ".wav"
                or not 0 < size <= 32 * 1024 * 1024
                or not 0 < length <= 32 * 1024 * 1024
            ):
                raise ValueError(f"Invalid ZIP entry {name!r}")
            inflater = zlib.decompressobj(-15)
            payload = inflater.decompress(src.read(size), length + 1)
            if (
                not inflater.eof
                or inflater.unused_data
                or len(payload) != length
                or zlib.crc32(payload) != crc
            ):
                raise ValueError(f"Corrupt ZIP entry {name!r}")
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as out:
                out.write(payload)
            remaining.remove(name)
    if remaining:
        raise ValueError("ZIP range missing required recordings")
