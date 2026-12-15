"""Daybreak. A deterministic, fully synthetic drum kit. CC0-1.0."""

from math import pi

import numpy as np

RATE = 48000
OS = 2 * RATE

# MIDI, voice, render time, loudest layer peak (dBFS)
VOICES = [
    (35, "Sub Kick", 0.98, -2.0),
    (36, "Kick", 0.59, -2.5),
    (37, "Side Stick", 0.19, -6.0),
    (38, "Snare", 0.43, -3.0),
    (39, "Clap", 0.36, -4.0),
    (40, "Snap Snare", 0.34, -3.5),
    (41, "Floor Tom", 0.72, -3.5),
    (42, "Closed Hat", 0.145, -8.0),
    (44, "Pedal Hat", 0.21, -8.0),
    (45, "Low Tom", 0.57, -3.5),
    (46, "Open Hat", 0.73, -7.5),
    (48, "High Tom", 0.49, -3.5),
    (49, "Crash", 1.82, -6.0),
    (51, "Ride", 1.48, -7.0),
    (54, "Tambourine", 0.37, -7.0),
    (56, "Cowbell", 0.48, -6.0),
    (62, "Muted Conga", 0.19, -5.5),
    (63, "High Conga", 0.41, -5.0),
    (64, "Low Conga", 0.48, -5.0),
    (70, "Shaker", 0.20, -8.0),
    (75, "Claves", 0.16, -6.0),
    (76, "Woodblock", 0.24, -6.0),
]


class Hit:
    """Synthesize a single strike at double rate, with independent noise per take."""

    def __init__(self, key, length, layer, take):
        self.key = key
        self.v = (0.30, 0.62, 1.0)[layer]
        self.rng = np.random.default_rng([209, key, layer, take])
        self.t = np.arange(2 * round(RATE * length)) / OS
        self.decay = self.rng.uniform(0.966, 1.034) * (0.83 + 0.17 * self.v)
        self.pitch = 2 ** (self.rng.uniform(-9, 9) / 1200)

    def env(self, tau, attack=0.0002, delay=0):
        t = np.maximum(0, self.t - delay) if delay else self.t
        return -np.expm1(-t / attack) * np.exp(-t / (tau * self.decay))

    def tone(self, hz, bend=0, tau=0.01, phase=0):
        cycles = hz * self.t - bend * tau * np.expm1(-self.t / tau)
        return np.sin(2 * pi * self.pitch * cycles + phase)

    def noise(self, low, high):
        # Draw directly in frequency space. Soft band edges keep resonances broad.
        n = len(self.t)
        f = np.fft.rfftfreq(n, 1 / OS)
        band = (1 - np.exp(-(f / low)**4)) * np.exp(-(f / high)**6)
        a, b = self.rng.standard_normal((2, len(f)))
        y = np.fft.irfft((a + 1j * b) * band, n)
        return y / np.sqrt(np.mean(y * y))

    def modes(self, base, modes, tau, bend=0, sweep=0.011):
        out = np.zeros_like(self.t)
        for ratio, amp, decay in modes:
            weight = self.rng.uniform(0.88, 1.12) * (self.v ** min(0.8, 0.15 * (ratio - 1)))
            osc = self.tone(base * ratio, bend * ratio, sweep, self.rng.uniform(-0.5, 0.5))
            out += amp * weight * self.env(tau * decay) * osc
        return out

    def kick(self):
        # Relaxing skin pitch with separate beater impact and shell resonance.
        sub = self.key == 35
        f, sustain = (46.25, 0.156) if sub else (55, 0.083)
        v = self.v
        cycles = (f * self.t - 0.95 * np.expm1(-self.t / 0.023)
                  - (0.40 + 0.6 * v) * np.expm1(-self.t / 0.0035))
        phase = 2 * pi * self.pitch * cycles
        body = self.env(sustain, 0.00065) * np.sin(phase)
        body += (0.08 + 0.12 * v) * self.env(0.038) * np.sin(phase * 2.025 + 0.3)
        shell = self.env(0.022) * self.tone(f * 3.53, 65, 0.014)
        impact = self.env(0.0028, 0.00009) * self.noise(1400, 3200 + 5500 * v)
        thump = self.env(0.009) * self.noise(290, 1050)
        y = body + (0.105 if sub else 0.23) * shell
        y += (0.58 if sub else 1) * (0.22 * v * impact + 0.13 * thump)
        return np.tanh((1.0 + 0.83 * v) * y)

    def snare(self):
        snap = self.key == 40
        v = self.v
        base, decay = (209, 0.040) if snap else (178, 0.064)
        shell = self.modes(base, [(1, 1, 1), (1.59, 0.52, 0.65), (2.10, 0.3, 0.38),
                                  (2.72, 0.24, 0.32), (3.91, 0.15, 0.25)],
                           decay, 30 + 55 * v)
        # A brief compressed crack, then wires rattling against the lower head.
        crack = self.env(0.008, 0.00011) * self.noise(1200, 3200 + 5500 * v)
        buzz = self.noise(610, 4000) + (0.32 + 0.56 * v) * self.noise(3300, 11700)
        loose = 1 + 0.14 * self.noise(65, 510)
        wires = buzz * loose * self.env(0.043 if snap else 0.062, 0.0023, 0.0012)
        return np.tanh((0.94 + 0.41 * v) * (shell + 0.42 * v * crack)
                       + (0.53 if snap else 0.4) * wires)

    def clap(self):
        y = np.zeros_like(self.t)
        spacing = self.rng.uniform(0.008, 0.012)
        for i, amp in enumerate((0.66, 0.91, 0.73, 1)):
            time = i * spacing * self.rng.uniform(0.96, 1.04)
            hands = self.noise(730, 1730) + 0.51 * self.noise(1750, 3300 + self.v * 4100)
            y += amp * self.env(0.007 if i < 3 else 0.015, 0.00028, time) * hands
        y += 0.37 * self.env(0.050, 0.009, 2 * spacing) * self.noise(490, 3800)
        return np.tanh(0.74 * y)

    def skin(self):
        f, tau = {41: (87.3, 0.102), 45: (116.5, 0.079), 48: (155.6, 0.067),
                  62: (280, 0.022), 63: (246.9, 0.057), 64: (185, 0.069)}[self.key]
        conga = self.key >= 62
        v = self.v
        modes = ([(1, 1, 1), (1.48, 0.55, 0.6), (2.34, 0.27, 0.5), (3.86, 0.3, 0.22)]
                 if conga else [(1, 1, 1), (1.58, 0.41, 0.62), (2.16, 0.21, 0.43),
                                (2.63, 0.13, 0.56), (3.47, 0.16, 0.23)])
        membrane = self.modes(f, modes, tau, f * (0.09 + 0.24 * v), 0.008 if conga else 0.023)
        knock = self.env(0.007) * self.noise(650, 2300 + 3400 * v)
        air = self.env(0.024, 0.00095) * self.noise(290, 920)
        return np.tanh(1.26 * membrane + (0.29 if conga else 0.22) * v * knock + 0.13 * air)

    def blocks(self):
        f, tau, modes = {
            37: (519, 0.023, [(1, 0.62, 1), (1.8, 0.5, 0.7), (3.21, 1, 0.76), (5.04, 0.39, 0.43)]),
            56: (543, 0.067, [(1, 1, 1), (1.481, 0.92, 0.78), (2.65, 0.3, 0.34),
                              (3.27, 0.39, 0.29), (5.59, 0.22, 0.21), (8.1, 0.15, 0.15)]),
            75: (2130, 0.022, [(1, 1, 1), (1.09, 0.31, 0.46), (2.94, 0.2, 0.27)]),
            76: (755, 0.032, [(1, 1, 1), (1.51, 0.53, 0.72), (2.74, 0.32, 0.52),
                              (4.12, 0.23, 0.24)])
        }[self.key]
        wood = self.modes(f, modes, tau, 0.03 * f, 0.0023)
        tap = self.env(0.0036, 0.00009) * self.noise(910, 3200 + 5600 * self.v)
        return np.tanh(wood + (0.2 + 0.24 * self.v) * tap)

    def plate(self):
        tau = {42: 0.019, 44: 0.027, 46: 0.098, 49: 0.248, 51: 0.202}[self.key]
        hat, ride = self.key <= 46, self.key == 51
        v = self.v
        # Dense noisy flexural modes under a sparse, gently beating metallic ring.
        bloom = self.env(tau, 0.00091 if hat else (0.016 if ride else 0.009))
        body = self.noise(2600 if hat else 840, 6900 if hat else 4300)
        top = self.noise(5100 if hat else 3100, 9300 + 6200 * v)
        wash = body * (0.33 if hat else 0.52) * bloom
        wash += (0.61 + 0.44 * v) * top * self.env(tau * 0.74, 0.001 if hat else 0.004)
        ring = np.zeros_like(self.t)
        start = 1940 if hat else 610
        for f in np.geomspace(start, 11900 if hat else 7600, 20):
            center = f * self.rng.uniform(0.965, 1.035)
            tail = tau * self.rng.uniform(0.66, 1.05)
            envelope = self.env(tail, 0.0004 if hat else 0.0035)
            for offset in [0, self.rng.uniform(3, 23)]:
                ring += envelope * self.tone(center + offset, phase=self.rng.uniform(0, 2 * pi))
        y = wash + (0.089 if hat else 0.106) * ring
        if ride:
            ping = self.modes(945, [(1, 1, 1), (1.47, 0.61, 0.54), (2.83, 0.98, 0.3),
                                    (4.3, 0.67, 0.24), (6.13, 0.42, 0.22)], 0.12)
            y += 0.96 * ping
        if self.key == 44:
            y *= self.env(0.082, 0.006)
            y += 0.64 * self.env(0.015, 0.001, 0.009) * self.noise(1800, 8300)
        else:
            y += (0.42 + 0.54 * v) * self.env(0.005) * self.noise(1900, 11000)
        return np.tanh(0.52 * y)

    def rattle(self):
        tamb = self.key == 54
        # Random collision clusters share one gesture. The jingles ring past it.
        count = 11 if tamb else 65
        duration = 0.021 if tamb else 0.046
        contacts = np.zeros_like(self.t)
        for i in range(count):
            delay = self.rng.beta(1.2, 2.3) * duration if i else 0
            tau = self.rng.uniform(0.002, 0.008)
            contacts += self.rng.uniform(0.2, 1.0) * self.env(tau, 0.00018, delay)
        contacts /= max(contacts)
        grit = self.noise(2900, 8400 + 6200 * self.v)
        y = (contacts + 0.21 * self.env(0.028, 0.002)) * grit
        if tamb:
            y += 0.51 * self.noise(4200, 10500) * self.env(0.048, 0.007)
            for i in range(6):
                f = self.rng.uniform(3700, 7850)
                envelope = self.env(0.043, 0.00048, self.rng.uniform(0, 0.02))
                y += 0.21 * (self.tone(f) + self.tone(1.021 * f)) * envelope
            y += 0.55 * self.env(0.014) * self.tone(614, 110)
        return np.tanh(0.68 * y)

    def render(self, peak):
        if self.key in (35, 36):
            y = self.kick()
        elif self.key in (38, 40):
            y = self.snare()
        elif self.key == 39:
            y = self.clap()
        elif self.key in (41, 45, 48, 62, 63, 64):
            y = self.skin()
        elif self.key in (37, 56, 75, 76):
            y = self.blocks()
        elif self.key in (54, 70):
            y = self.rattle()
        else:
            y = self.plate()

        # Remove DC without raising the noise floor past the end of the hit.
        bias = self.env(0.026, 0.002)
        y -= bias * (y.sum() / bias.sum())
        x = np.arange(-64, 65) * 0.45
        kernel = np.sinc(x) * np.kaiser(len(x), 9)
        y = np.convolve(y, kernel / kernel.sum(), 'same')[::2]
        y[:8] *= np.sin(np.linspace(0, pi / 2, 8))**2
        fade = min(int(0.05 * RATE), len(y) // 7)
        y[-fade:] *= np.cos(np.linspace(0, pi / 2, fade))**2
        return y * (10 ** (peak / 20) / np.max(np.abs(y)))


def write_wave(file, signal, rng):
    import wave
    dither = rng.random(len(signal)) - rng.random(len(signal))
    pcm = np.rint(signal * 8388607 + dither).astype('<i4')
    pcm[0] = pcm[-1] = 0
    data = pcm.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    with wave.open(str(file), 'wb') as wav:
        wav.setparams((1, 3, RATE, 0, 'NONE', 'not compressed'))
        wav.writeframes(data)


def build(root):
    import json
    from pathlib import Path

    dest = Path(root) / 'daybreak'
    (dest / 'samples').mkdir(parents=True, exist_ok=True)
    pack = {
        "id": "daybreak",
        "title": "Daybreak",
        "family": "percussion",
        "description": "22 synthesized drum voices with warm tuned skins, wire snares, a deep sub kick and bright, shimmery metals. Three velocity layers and three round robins per key.",
        "samples": [],
    }
    sfz = [
        '// Daybreak | CC0-1.0',
        '<global> loop_mode=one_shot pitch_keytrack=0 amp_veltrack=42',
    ]
    for key, name, length, peak in VOICES:
        choke = ' group=1 off_by=1 off_mode=fast' if key in (42, 44, 46) else ''
        sfz.extend(['', f'// {name}', f'<group> key={key} seq_length=3{choke}'])
        for layer, (lo, hi, velocity, gain) in enumerate([
            (1, 55, 32, -9.0), (56, 96, 80, -4.0), (97, 127, 115, 0.0)
        ]):
            for take in (1, 2, 3):
                slug = name.lower().replace(' ', '-')
                file = f'samples/{key}-{slug}-v{velocity:03d}-r{take}.wav'
                hit = Hit(key, length, layer, take)
                write_wave(dest / file, hit.render(peak + gain), hit.rng)
                pack['samples'].append({
                    'file': file, 'name': name, 'note': key, 'velocity': velocity, 'rr': take,
                })
                sfz.append(f'<region> lovel={lo} hivel={hi} seq_position={take} sample={file}')
    (dest / 'daybreak.sfz').write_text('\n'.join(sfz) + '\n', encoding='utf-8')
    (dest / 'pack.json').write_text(json.dumps(pack, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output')
    build(parser.parse_args().output)
