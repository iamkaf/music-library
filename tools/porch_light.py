"""Render Porch Light from verified local instruments. Requires NumPy, SciPy, SoundFile and FFmpeg."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

RATE = 44100
# Dotted quarter = 78 in 6/8.
STEP = 60 / 78 / 3
PACKS = ("jrhodes-gm", "sardin-music-box", "spectmorph-voices", "drumbrute")
BASE = Path(__file__).resolve().parents[1]


def render(root, output):
    mix = np.zeros((RATE * 34, 2))
    sources = {}
    inventories = {
        p: json.loads((BASE / "origins" / (p + ".json")).read_bytes()) for p in PACKS
    }

    def note(
        part,
        path,
        step,
        duration,
        level,
        pan=0,
        transpose=0,
        offset=0,
        loop=None,
        attack=0.003,
        release=0.2,
    ):
        pack = PACKS[part]
        name = path.relative_to(root / pack).as_posix()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != inventories[pack][name]:
            raise ValueError(name)
        sources[pack, name] = {"pack": pack, "path": name, "sha256": digest}
        samples, sr = sf.read(path, always_2d=True)
        mono = samples.mean(axis=1)
        length = round(duration * STEP * RATE)
        pos = offset + np.arange(length) * sr / RATE * 2 ** (transpose / 12)
        if loop:
            lo, hi = loop
            pos[pos > hi] = lo + (pos[pos > hi] - lo) % (hi - lo + 1)
        x = np.interp(pos, np.arange(len(mono)), mono, right=0)
        x /= np.max(abs(x))
        t = np.arange(length) / RATE
        x *= np.minimum(1, t / attack) * np.clip((length / RATE - t) / release, 0, 1)
        start = round((0.12 + step * STEP) * RATE)
        mix[start : start + length] += (x * level)[:, None] * np.sqrt(
            [1 - pan, 1 + pan]
        )

    keys = list((root / PACKS[0]).rglob("*.wav"))

    def piano(pitch, step, duration, level):
        def pitch_of(f):
            return int(f.name.split("_")[1])

        f = min(keys, key=lambda f: abs(pitch_of(f) - pitch))
        note(
            0,
            f,
            step,
            duration,
            level,
            (pitch - 55) * 0.013,
            pitch - pitch_of(f),
            release=0.38,
        )

    def mapped(part, filename, key, step, duration, gain, pan):
        for line in (BASE / "maps" / (filename + ".sfz")).read_text().splitlines():
            if not line.startswith("<region>"):
                continue
            desc, sample = line.split(" sample=")
            params = {k: int(v) for k, v in re.findall(r"(\w+)=(-?\d+)", desc)}
            if params["lokey"] <= key <= params["hikey"]:
                voice = part == 2
                note(
                    part,
                    root / PACKS[part] / sample,
                    step,
                    duration,
                    gain,
                    pan,
                    key - params["pitch_keycenter"] + params["tune"] / 100,
                    params["offset"],
                    (params["loop_start"], params["loop_end"]) if voice else None,
                    0.19 if voice else 0.002,
                    0.36 if voice else 0.14,
                )
                return
        raise ValueError((filename, key))

    # Bass, rolled voicings, music-box answer and three independent vocal parts.
    score = [
        (41, [53, 60, 63, 68], [(1, 72), (3, 75), (4.5, 77)], None),
        (37, [53, 56, 60, 63], [(0, 80), (3.5, 77), (5, 75)], None),
        (32, [51, 55, 60, 63], [(0, 72), (2, 70), (4, 68)], None),
        (39, [51, 58, 65, 67], [(1, 70), (4, 75)], None),
        (41, [53, 60, 63, 68], [(0, 77), (2, 80), (4, 84)], (53, 60, 68)),
        (37, [53, 56, 60, 63], [(1, 82), (3, 80), (5, 77)], (49, 56, 65)),
        (34, [53, 56, 61, 65], [(0, 73), (3, 72), (4.5, 70)], (46, 56, 65)),
        (36, [52, 55, 58, 67], [(1, 79), (4, 75)], (48, 55, 64)),
        (41, [53, 56, 60, 63], [(0, 77), (1.5, 80), (3, 84), (5, 87)], (53, 60, 68)),
        (37, [53, 56, 60, 65], [(0, 89), (2, 87), (3.5, 84)], (49, 56, 72)),
        (39, [51, 58, 65, 67], [(0, 82), (3, 79), (5, 75)], (51, 58, 67)),
        (32, [51, 56, 60, 70], [(0, 80), (2, 75), (3, 72), (5, 68)], (44, 60, 68)),
    ]
    for bar, (bass, chord, chimes, voices) in enumerate(score):
        start = bar * 6
        last = bar == 11
        piano(bass, start, 11 if last else 6.8, 0.38)
        for j, p in enumerate(chord):
            piano(
                p,
                start + 0.06 + j * 0.10,
                11 if last else 6.6 - j * 0.16,
                0.18 - 0.013 * j,
            )
        if not last:
            piano(chord[1], start + 3.08, 2.8, 0.097)
            piano(chord[3], start + 4.04, 2.15, 0.089)
        for j, (t, p) in enumerate(chimes):
            mapped(
                1,
                PACKS[1],
                p,
                start + t,
                6,
                0.155 if j == 0 else 0.112,
                (-0.32, 0.22, 0.06)[j % 3],
            )
        if voices:
            for j, role in enumerate(("Bass", "Tenor", "Soprano")):
                vowel = "Ah" if bar in (8, 9, 10) else "Oh"
                mapped(
                    2,
                    f"spectmorph-voices--{role}-{vowel}",
                    voices[j],
                    start + j * 0.04,
                    (8.8 if last else 6.4),
                    (0.085, 0.075, 0.113)[j],
                    (-0.17, 0.24, -0.07)[j],
                )
        if 2 <= bar < 11:

            def hit(tag, t, gain, pan=0, start=start):
                f = next((root / PACKS[3]).rglob("DB" + tag + ".wav"))
                note(3, f, start + t, 3, gain, pan, attack=0.001, release=0.045)

            hit("BD 03", 0, 0.42)
            if bar % 2:
                hit("BD 01", 4.5, 0.28)
            hit("SD 02", 3.05, 0.154, -0.07)
            for i in (0, 1, 2, 3, 4, 5):
                hit(
                    "HH 03" if i % 3 else "HH 01",
                    i + 0.025,
                    0.047 if i % 3 else 0.065,
                    0.28,
                )
            if bar in (3, 7):
                hit("TM 03", 5, 0.135, -0.23)
    mix = sosfilt(butter(2, 38, fs=RATE, btype="highpass", output="sos"), mix, axis=0)
    rng = np.random.default_rng(23)
    t = np.arange(int(2.2 * RATE)) / RATE
    for i in range(2):
        ir = rng.normal(size=len(t)) * np.exp(-3.3 * t)
        ir[t < 0.031] = 0
        ir = sosfilt(
            butter(2, [260, 6800], btype="bandpass", fs=RATE, output="sos"), ir
        )
        mix[:, i] += fftconvolve(mix[:, i], ir / np.linalg.norm(ir))[: len(mix)] * 0.236
    mix[-RATE * 2 :] *= np.linspace(1, 0, RATE * 2)[:, None]
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-f",
            "f32le",
            "-ar",
            str(RATE),
            "-ac",
            "2",
            "-i",
            "-",
            "-af",
            "loudnorm=I=-16:TP=-2:LRA=10",
            "-ar",
            str(RATE),
            "-b:a",
            "224k",
            str(output),
        ],
        input=mix.astype("<f").tobytes(),
        check=True,
    )
    print(json.dumps(list(sources.values()), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.source, args.output)
