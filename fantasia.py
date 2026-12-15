"""Restore the 16-bit recordings stored in the pinned Dagu patch."""

import hashlib
import struct
import sys
import wave
import zipfile
from array import array


def render_samples(source, fantasia, dest):
    with zipfile.ZipFile(source) as package:
        data = package.read(fantasia["patch"])
    if (
        data[:12] != b"FMSINST1\x04\x00\x00\x00"
        or hashlib.sha256(data).hexdigest() != fantasia["sha256"]
    ):
        raise ValueError("Unexpected Dagu patch")
    for name, sample in fantasia["samples"].items():
        offset = sample["offset"]
        label = sample["zone"].encode("ascii")
        head = offset - len(label)
        rate, frames = struct.unpack_from("<dI", data, head - 12)
        if (
            data[head:offset] != label
            or frames != sample["frames"]
            or rate != 44100
            or offset + 8 * frames > len(data)
        ):
            raise ValueError(f"Unexpected Dagu zone {name}")
        # Each float in the two consecutive channel planes is an exact multiple of 1/32768.
        pcm = array("h")
        for (value,) in struct.iter_unpack("<f", data[offset : offset + 8 * frames]):
            scaled = value * 32768
            if not scaled.is_integer() or not -32768 <= scaled <= 32767:
                raise ValueError(f"Unexpected precision in {name}")
            pcm.append(int(scaled))
        # FMSI stores the complete left channel before the complete right.
        stereo = array("h", [0]) * (2 * frames)
        stereo[0::2] = pcm[:frames]
        stereo[1::2] = pcm[frames:]
        if sys.byteorder == "big":
            stereo.byteswap()
        with wave.open(str(dest / name), "wb") as output:
            output.setparams((2, 2, 44100, frames, "NONE", "not compressed"))
            output.writeframes(stereo.tobytes())
