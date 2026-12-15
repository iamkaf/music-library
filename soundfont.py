"""Rewrap the linked PCM pairs in the pinned Mustel SF2. No DSP or resampling."""

import struct
import wave


def render_pairs(source, pairs, dest):
    # This reader only handles the specific SF2 layout checked into the catalog.
    data = source.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"sfbk":
        raise ValueError("Expected a RIFF SoundFont")
    start = data.index(b"sdtasmpl") + 12
    size = struct.unpack_from("<I", data, start - 4)[0]
    headers = data.rindex(b"shdr", start + size)
    length = struct.unpack_from("<I", data, headers + 4)[0]
    rows = list(
        struct.iter_unpack("<20sIIIIIBbHH", data[headers + 8 : headers + 8 + length])
    )
    for name, info in pairs.items():
        i, j = info["left"], info["right"]
        lch, rch = rows[i], rows[j]
        n = lch[2] - lch[1]
        if (
            lch[8:] != (j, 4)
            or rch[8:] != (i, 2)
            or lch[5:8] != rch[5:8]
            or rch[2] - rch[1] != n
            or n <= 0
            or 2 * max(lch[2], rch[2]) > size
        ):
            raise ValueError(f"Bad stereo pair {name}")
        frames = bytearray(4 * n)
        for channel, row in enumerate((lch, rch)):
            pcm = data[start + 2 * row[1] : start + 2 * row[2]]
            frames[2 * channel :: 4] = pcm[::2]
            frames[2 * channel + 1 :: 4] = pcm[1::2]
        path = dest / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(path), "wb") as w:
            w.setparams((2, 2, lch[5], n, "NONE", "not compressed"))
            w.writeframes(frames)
