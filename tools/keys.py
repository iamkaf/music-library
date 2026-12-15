"""Three original multisampled keyboards. All oscillators start here."""

import math
import json
import struct
import sys
from pathlib import Path
from math import tau

import numpy as np


def hz(note):
    return 440.0 * 2.0 ** ((note - 69) / 12.0)


def edge(t, seconds):
    """Raised cosine from silence to unity with zero slope at both ends."""
    return np.sin((math.pi / 2.0) * np.clip(t / seconds, 0.0, 1.0)) ** 2


def strike(x, rng, sr, low, high, decay, level):
    """A short band of felt or contact noise, with no filter state at either end."""
    n = int(sr * decay * 10)
    t = np.arange(n) / sr
    f = np.fft.rfftfreq(n, 1 / sr)
    shape = (1 - np.exp(-(f / low) ** 2)) * np.exp(-(f / high) ** 2)
    tap = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * shape, n=n)
    x[:n] += tap * (level / tap.std()) * np.exp(-t / decay) * edge(t, .0007) * edge(t[-1] - t, .006)


def tine(note, strength, sr, rng):
    """Struck tine, coupled resonator and a nonlinear electric pickup."""
    f = hz(note)
    v = strength
    register = (note - 36) / 48
    t = np.arange(round(sr * (7.0 - 3.3 * register))) / sr
    # The hammer momentarily stretches the tine. The main bar and resonator
    # have slightly different frequencies and damping constants.
    phase = tau * f * (t - .00024 * v * np.expm1(-t / .039))
    decay = 1.72 - .92 * register
    beat = .38 + .55 * register + rng.uniform(-.04, .04)
    bar = (.78 * np.sin(phase) * np.exp(-t / (.82 * decay))
           + .22 * np.sin(phase + tau * beat * t) * np.exp(-t / (1.25 * decay)))
    bar *= edge(t, .005 - .003 * v)
    # A pickup mounted off-centre produces more even harmonics as the
    # excursion increases. Keep the upper keyboard soft and free of aliasing.
    drive = (.18 + .95 * v) * (1 - .28 * register)
    x = np.tanh(drive * bar) / drive
    x += (.060 + .19 * v) * np.sin(2 * phase - .72) * np.exp(-2.7 * t / decay) * edge(t, .003)
    x += (.015 + .09 * v) * np.sin(3 * phase + .25) * np.exp(-4.2 * t / decay) * edge(t, .002)
    # Bending modes of the tine give hard strikes a brief metallic bark.
    for ratio, gain, lifetime in [(4.02, .092, .18), (6.263, .16, .122), (17.53, .049, .036)]:
        frequency = f * ratio
        if frequency < sr * .37:
            a = gain * (.11 + v ** 2) / (1 + (frequency / 4000) ** 2)
            x += a * np.sin(ratio * phase + rng.uniform(-.6, .6)) * np.exp(-t / lifetime) * edge(t, .0012)
    # A lower pitched, short-lived knock under the attack.
    x += (.055 + .105 * v) * np.sin(tau * (135 + .18 * f) * t) * np.exp(-t / .012) * edge(t, .001)
    strike(x, rng, sr, 530, 2100 + 3100 * v, .0044, .006 + .016 * v)
    return x * edge(t[-1] - t, .41)


def glass(note, strength, sr, rng):
    """A graduated set of struck glass bars, with paired modes."""
    f = hz(note)
    register = (note - 36) / 48
    v = strength
    t = np.arange(round(sr * (5.7 - 2.25 * register))) / sr
    x = np.zeros_like(t)
    # Ratio, energy, lifetime, and the split between the pair of modes.
    modes = [
        (1.000, 1.0, 1.10, .56),
        (2.006, .31, .71, 1.04),
        (2.762, .21, .20, 1.46),
        (3.997, .32, .32, 2.23),
        (5.404, .16, .11, 2.91),
        (6.138, .09, .21, 3.48),
        (8.932, .08, .074, 4.32),
        (12.01, .048, .043, 5.01),
        (15.77, .038, .024, 5.67),
    ]
    for ratio, amp, life, split in modes:
        freq = ratio * f
        if freq > sr * .375:
            continue
        if ratio > 1:
            amp *= (.27 + .82 * v) / (1 + (freq / (4200 + 1700 * v)) ** 2)
        lifetime = life * (1 - .44 * register)
        phase = tau * freq * t + rng.uniform(-.7, .7)
        drift = split * (.72 + .71 * register)
        # Asymmetric doublets retain a stable pitch even in the lowest notes.
        wave = .81 * np.sin(phase) + .19 * np.sin(phase + tau * drift * t)
        x += amp * wave * np.exp(-t / lifetime)
    x *= edge(t, .0034 - .0024 * v)
    strike(x, rng, sr, 1150, 5800 + 3300 * v, .003, .013 + .037 * v)
    return x * edge(t[-1] - t, .36)


def tide(note, sr, rng):
    """A phase-locked stereo pad with continuous motion across the loop."""
    f = hz(note)
    cycles = round(f * 6.22)
    n = round(cycles * sr / f)
    # The loop is an integer number of periods. Harmonics, detuning, and
    # amplitude motion all use exact FFT bins. No splice or crossfade.
    spectrum = np.zeros((n // 2 + 1, 2), dtype=complex)
    for h in range(1, 49):
        if h * f > .35 * sr:
            break
        p = h * cycles
        # Warm rolloff and two gently resonant bands.
        tone = (1 + .52 * math.exp(-((h * f - 760) / 280) ** 2)
                + .81 * math.exp(-((h * f - 2240) / 510) ** 2))
        a = tone / (h ** 1.26 * (1 + (h * f / 4900) ** 2))
        if h % 2 == 0:
            a *= .72
        # Central voice. A phase-dispersed upper register avoids large peaks.
        phase = rng.uniform(0, tau)
        core = a * np.exp(1j * phase)
        spectrum[p] += core
        sway = np.exp(1j * rng.uniform(0, tau))
        motion = min(.21, .022 * h)
        spectrum[p + 1] += motion * core * sway
        spectrum[p - 1] += motion * core * sway.conjugate()
        # A symmetric pair of unison voices on each side. Less width
        # below 140 Hz keeps the bass stable on mono playback.
        width = min(1, h * f / 140)
        for side, cents in enumerate((4.1, 6.7)):
            offset = h * max(1, round(cycles * (2 ** (cents / 1200) - 1)))
            for sign in (-1, 1):
                detuned = p + sign * offset
                phase = rng.uniform(0, tau)
                voice = .33 * width * a * np.exp(1j * phase)
                spectrum[detuned, side] += voice
                spectrum[detuned, 1 - side] += voice * (1 - .94 * width)
    loop = np.fft.irfft(spectrum, n=n, axis=0) * n
    start, release = round(.56 * sr), round(.75 * sr)
    x = np.concatenate((loop[-start:], loop, loop[:release]))
    x[:start] *= edge(np.arange(start) / sr, .51)[:, None]
    x[-release:] *= edge(np.arange(release)[::-1] / sr, .72)[:, None]
    return x, (start, start + n)


def write_wav(path, x, note, sr, loop, rng):
    """24-bit little-endian PCM, triangular dither, root note and loop metadata."""
    channels = 1 if x.ndim == 1 else x.shape[1]
    dither = rng.random(x.shape) - rng.random(x.shape)
    if loop:
        # Preserve exact continuity through the sampler interpolation window.
        i, j = loop
        dither[j - 512:j + 512] = dither[i - 512:i + 512]
    dither[[0, -1]] = 0
    pcm = np.rint(x * (2 ** 23) + dither).astype('<i4')
    if np.max(np.abs(pcm)) >= 2 ** 23:
        raise ValueError(f'Clipped {path}')
    audio = pcm.view('u1').reshape(-1, 4)[:, :3].tobytes()
    fmt = struct.pack('<HHIIHH', 1, channels, sr, sr * 3 * channels, 3 * channels, 24)
    smpl = struct.pack('<9I', 0, 0, round(1e9 / sr), note, 0, 0, 0, int(loop is not None), 0)
    if loop:
        # Both WAVE smpl and SFZ use the index of the final included frame.
        smpl += struct.pack('<6I', 0, 0, loop[0], loop[1] - 1, 0, 0)

    def chunk(tag, data):
        return tag + struct.pack('<I', len(data)) + data + (b'\0' if len(data) % 2 else b'')

    body = b'WAVE' + chunk(b'fmt ', fmt) + chunk(b'smpl', smpl) + chunk(b'data', audio)
    path.write_bytes(chunk(b'RIFF', body))


def key_name(note):
    names = ('C', 'Cs', 'D', 'Ds', 'E', 'F', 'Fs', 'G', 'Gs', 'A', 'As', 'B')
    return names[note % 12] + str(note // 12 - 1)


def build(root, ident, title, family, description, voice, layers, release, seed):
    sr = 48000
    path = root / ident
    (path / 'samples').mkdir(parents=True, exist_ok=True)
    samples = []
    sfz = [f'// {title}', f'// {description}', '',
           f'<group> volume=-7 amp_veltrack=77 ampeg_release={release}']
    step = 6 if voice is tide else 4
    roots = range(36, 85, step)
    for note in roots:
        lo = 33 if note == 36 else note - step // 2
        hi = 87 if note == 84 else note + step // 2 - 1
        for index, (velocity, strength) in enumerate(layers):
            low = 1 if index == 0 else (layers[index - 1][0] + velocity) // 2 + 1
            high = 127 if index == len(layers) - 1 else (velocity + layers[index + 1][0]) // 2
            filename = f'samples/{ident}-{key_name(note)}-v{velocity:03d}.wav'
            rng = np.random.default_rng([seed, note])
            loop = None
            if voice is tide:
                x, loop = voice(note, sr, rng)
                ref = x[loop[0]:loop[1]]
            else:
                x = voice(note, strength, sr, rng)
                ref = x[:sr // 5]
            # Match body loudness across the keyboard. Retain attack peaks
            # and let the sampler apply the main velocity-to-gain curve.
            target = .30 * 10 ** ((60 - note) * .05 / 20) * (.94 + .06 * strength)
            x *= min(.79 / np.abs(x).max(), target / np.sqrt((ref ** 2).mean()))
            write_wav(path / filename, x, note, sr, loop,
                      np.random.default_rng([seed, note, velocity]))
            sample = dict(file=filename, note=note, velocity=velocity, rr=1, name=title)
            mode = 'loop_mode=no_loop'
            if loop:
                sample.update(loopStart=loop[0], loopEnd=loop[1])
                mode = f'loop_mode=loop_continuous loop_start={loop[0]} loop_end={loop[1] - 1}'
            sfz.append(f'<region> sample={filename} pitch_keycenter={note} lokey={lo} hikey={hi} '
                       f'lovel={low} hivel={high} {mode}')
            samples.append(sample)
    (path / f'{ident}.sfz').write_text('\n'.join(sfz) + '\n', encoding='utf-8')
    pack = dict(id=ident, title=title, family=family, description=description, samples=samples)
    (path / 'pack.json').write_text(json.dumps(pack, indent=2) + '\n', encoding='utf-8')


def main(root):
    build(root, 'amber-tines', 'Amber Tines', 'keys',
          'A dry electric piano with a soft hammer, beating tines and a bright pickup bark on hard strikes.',
          tine, [(36, .14), (80, .53), (118, 1.)], .22, 112)
    build(root, 'cloud-glass', 'Cloud Glass', 'keys',
          'Paired glass resonances with a felt attack at low velocities and a harder mallet above them.',
          glass, [(48, .20), (112, 1.)], .74, 348)
    build(root, 'slow-tide', 'Slow Tide', 'synth',
          'A wide, slowly breathing stereo pad with a centered core and seamless sustain loops.',
          tide, [(100, 1.)], 1.38, 681)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python3 keys.py OUTPUTDIR')
    main(Path(sys.argv[1]))
