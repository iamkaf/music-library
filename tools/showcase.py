"""Afterglow. An original miniature for four instruments. CC0-1.0."""

import argparse
import hashlib
import json
import wave
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.signal import fftconvolve, resample_poly, butter, sosfilt
from fractions import Fraction
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("packs", type=Path, help="Folder with the four pack directories")
parser.add_argument("output", type=Path, help="Output MP3")
parser.add_argument("--keys", type=Path, help="Separate folder for keyboard packs")
args = parser.parse_args()
rate, beat = 48000, 60 / 94
frames = round(rate * (beat * 48 + 2.7))
rng = np.random.default_rng(129)
drums, bass, chords, lead, pad = [np.zeros((frames, 2)) for _ in range(5)]
bank, used = {}, {}
cursor = Counter()
for ident in ['daybreak', 'amber-tines', 'cloud-glass', 'slow-tide']:
    pack = (args.packs if ident == 'daybreak' else args.keys or args.packs) / ident
    bank[ident] = {}
    for sample in json.loads((pack / 'pack.json').read_text())['samples']:
        key = sample["note"], sample["velocity"], sample["rr"]
        bank[ident][key] = pack / sample['file']


def read(ident, key):
    path = bank[ident][key]
    if path not in used:
        used[path] = dict(pack=ident, path=path.relative_to(path.parent.parent).as_posix(),
                          sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    with wave.open(str(path), 'rb') as handle:
        data = handle.readframes(handle.getnframes())
        channels = handle.getnchannels()
    pcm = np.frombuffer(data, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
    signal = ((pcm[:, 0] << 8) | (pcm[:, 1] << 16) | (pcm[:, 2] << 24)) / 2147483648
    return signal.reshape(-1, channels)


def lay(track, clip, start, gain, pan):
    n = max(0, round(rate * (beat * (4 * bar + start) + 0.04)))
    clip = clip[:frames-n]
    track[n:n + len(clip)] += clip * gain * np.sqrt(np.array([1 - pan, 1 + pan]) / 2)


def key(track, start, length, note, velocity, pan=0):
    ident, tail = (('cloud-glass', 0.74) if track is lead else
                   ('slow-tide', 1.10) if track is pad else
                   ('amber-tines', 0.11 if track is bass else 0.27))
    closest = min(bank[ident], key=lambda p: (abs(note - p[0]), abs(velocity - p[1])))
    raw = read(ident, closest)
    ratio = Fraction(2**((closest[0]-note)/12)).limit_denominator(750)
    clip = resample_poly(raw, ratio.numerator, ratio.denominator, axis=0)
    t = np.arange(len(clip)) / rate
    env = np.cos(np.pi * 0.5 * np.clip((t - length * beat) / tail, 0, 1))**2
    lay(track, clip * env[:, None], start + rng.uniform(-.006, .007), (velocity / 110)**1.25, pan)


def kit(note, events):
    pan = {42: -.26, 44: -.26, 46: -.26, 49: -.42, 51: .38,
           48: -.28, 45: .06, 41: .36, 54: .46, 70: .31}.get(note, 0)
    for at, velocity in events:
        layer = 32 if velocity < 56 else 80 if velocity < 97 else 115
        clip = read('daybreak', (note, layer, 1 + cursor[note] % 3))
        cursor[note] += 1
        t = at / 4 + (.022 if at % 2 else 0) + rng.uniform(-.004, .004)
        if note in [37, 38, 39]:
            t += .015
        lay(drums, clip, t, (velocity / 127)**.84, pan)


# Bass, upper voicing, then melody (beat, duration, note, touch).
score = [
    (38, [54, 57, 61, 64], [(1, .67, 78, 86), (1.75, .18, 76, 68), (2, 1.2, 73, 90), (3.5, .42, 69, 64)]),
    (37, [52, 57, 61], [(0, 1.25, 71, 80), (1.5, .45, 69, 71), (2, .77, 64, 62), (3.5, .47, 73, 78)]),
    (35, [50, 54, 57, 61], [(0, 1.4, 74, 90), (1.5, .5, 73, 72), (2, .8, 71, 75), (3.25, .55, 66, 71)]),
    (42, [52, 57, 61], [(0, 1.62, 69, 83), (2.5, .48, 73, 75), (3, .38, 76, 79), (3.5, .46, 78, 90)]),
    (43, [54, 57, 59, 62], [(0, 1.3, 81, 94), (1.5, .42, 78, 78), (2, .93, 74, 89), (3.5, .31, 71, 74)]),
    (42, [50, 57, 61, 64], [(0, 1.12, 73, 89), (1.25, .22, 71, 65), (1.5, .48, 69, 72), (2.5, .51, 66, 68)]),
    (40, [50, 54, 55, 59], [(0, .68, 67, 81), (.75, .22, 69, 68), (1, 1.2, 71, 85), (2.5, .45, 74, 81), (3, .94, 78, 87)]),
    (33, [49, 55, 59, 64], [(0, 1.44, 76, 83), (2, .69, 73, 76), (2.75, .19, 74, 72), (3, .73, 76, 80)]),
    (35, [50, 54, 57, 61], [(0, .66, 78, 95), (.75, .2, 76, 73), (1, 1.23, 73, 87), (2.5, .43, 69, 69), (3, .92, 71, 83)]),
    (33, [50, 54, 57, 62], [(0, 1.21, 69, 83), (1.5, .33, 66, 75), (2, .75, 64, 63), (3, .78, 62, 69)]),
    (43, [50, 55, 58, 64], [(0, .76, 67, 78), (1, .76, 70, 72), (2, .71, 74, 79), (3, .76, 76, 71)]),
    (38, [54, 57, 59, 64], [(0, 2.0, 74, 81), (1.5, 1.8, 81, 49)]),
]
for bar, (root, voicing, line) in enumerate(score):
    end = bar >= 10
    groove = 2 <= bar < 10
    key(bass, 0, 3.8 if end else 2.35, root, 101 if groove else 84)
    if not end:
        key(bass, 2.5, .63, root + (12 if bar % 2 else 7), 84 if groove else 71)
        if groove:
            key(bass, 3.5, .406, score[bar + 1][0] + 1, 72)
    for j, note in enumerate(voicing):
        key(chords, j * (.063 if end else .018), 3.76 if end else 1.25 if groove else 2.9,
            note, 75 - j, -.32 + .15 * j)
        if groove:
            key(chords, 1.53 + j * .008, .38, note, 56, -.24 + .12 * j)
            key(chords, 2.75 + j * .009, .76, note, 66, -.22 + .12 * j)
        if bar > 0 and j < 3:
            key(pad, -.28, 4.05, note + 12, 64 if bar >= 4 else 46, 0)
    for at, dur, n, vel in line:
        key(lead, at, dur, n, vel, .07)
    if bar == 1:
        kit(44, [(10, 77), (14, 99)])
        kit(70, [(12, 51), (13, 62), (14, 85), (15, 82)])
    if groove:
        kit(36, [(0, 112), (6, 97), (10, 102)] + ([(15, 74)] if bar % 2 else []))
        if bar in (2, 3, 9):
            kit(37, [(4, 108), (12, 107)])
        else:
            kit(38, [(4, 98), (7, 41), (12, 105)])
            kit(39, [(12, 75)])
        kit(42, [(0, 81), (2, 103), (3, 52), (4, 69), (6, 90), (8, 75),
                 (10, 102), (11, 52), (12, 68)])
        kit(46 if bar % 2 else 42, [(14, 80)])
        if 4 <= bar <= 8:
            kit(70, [(i, [62, 51, 88, 62][i % 4]) for i in range(16)])
        if bar in (4, 8):
            kit(49, [(0, 83)])
        if bar == 7:
            kit(48, [(13, 75)])
            kit(45, [(14, 89)])
            kit(41, [(15, 95)])
    if bar == 10:
        kit(35, [(0, 87)])
        kit(49, [(0, 63)])

# Room, dotted-eighth echo, and a gentle kick duck on the bottom octave.
for bar in range(2, 10):
    for at in (0, 1.5, 2.5):
        i = round((beat * (bar * 4 + at) + .04) * rate)
        bass[i:i+11000] *= (1 - .5 * np.exp(-np.arange(11000) / 3500))[:, None]
lead_echo = np.zeros_like(lead)
for i in range(1, 4):
    delay = round(beat * .75 * i * rate)
    lead_echo[delay:] += lead[:-delay] * .24**i * ([.5, 1] if i % 2 else [1, .5])
wet = .08 * drums + .25 * lead + .15 * chords
for channel in (0, 1):
    t = np.arange(int(1.9 * rate)) / rate
    ir = rng.standard_normal(len(t)) * (t > .028) * np.exp(-t / .282)
    ir = sosfilt(butter(2, [260, 6300], fs=rate, btype='bandpass', output='sos'), ir)
    ir /= np.linalg.norm(ir)
    wet[:, channel] = fftconvolve(wet[:, channel], ir)[:frames]
mix = .86 * drums + .72 * bass + .34 * chords + .58 * (lead + lead_echo) + .24 * pad + .32 * wet
mix = np.tanh(1.35 * mix)
mix *= 0.85 / np.max(np.abs(mix))
mix[-rate:] *= np.cos(np.linspace(0, np.pi/2, rate))[:, None]**2
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(rate),
                '-ac', '2', '-i', '-', '-metadata', 'title=Afterglow', '-b:a', '256k', str(args.output)],
               input=mix.astype('<f4').tobytes(), check=True)
info = {
    "title": "Afterglow",
    "inputs": sorted(used.values(), key=lambda v: (v['pack'], v['path'])),
    "process": "Original twelve-bar arrangement in D at 94 BPM. Daybreak drums, Amber Tines on bass and chords, Cloud Glass melody and Slow Tide pad. Resampling, velocity layers, timing, stereo panning, room reflections, dotted eighth echo, bass ducking and light saturation. 256 kbps MP3."
}
args.output.with_name("showcase.json").write_text(json.dumps(info, indent=2) + "\n")
