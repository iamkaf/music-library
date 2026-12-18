![Music Library. A waveform from Afterglow, recorded with the four instruments in this repository.](art/cover.svg)

# Music Library

**Write the score. Ship the game. Keep the credits voluntary.**

Start with a quiet upright, a brushed snare and a cello. Or build a choir out of death metal growls and tuned water glasses. Every instrument here has a CC0 source, a short audition and a paper trail you can take home.

[Hear Afterglow](previews/afterglow.mp3) · [Hear the orchestra](previews/vsco-2-ce.mp3) · [Browse every pack](CATALOG.md) · [Contribute a sound](CONTRIBUTING.md)

| Packs | Sample files | Distinct file hashes | SFZ files | License |
| ---: | ---: | ---: | ---: | :--- |
| 125 | 54,518 | 54,438 | 2,819 | [CC0 1.0](LICENSE) |

## Third collection · 940 new sounds

[**Play Porch Light**](previews/porch-light.mp3) · [Read the score](tools/porch_light.py) · [Trace its 45 source files](previews.json)

The Rhodes starts alone. Listen for a mechanical music box answering it, then the DrumBrute and three singers. Open the listening room and select **New** for all 12 additions. Click **Track notes** on either piece to see exactly which files you heard.

| Instrument | Pack IDs | What to try |
| --- | --- | --- |
| [Sung vowels](previews/spectmorph-voices.mp3) | `spectmorph-voices voice-oohs` | Choose a solo register or combine soprano, tenor and bass. The [separate Oohs patch](previews/voice-oohs.mp3) rotates three performances per pitch. |
| [Rhodes Mark I](previews/jrhodes-gm.mp3) | `jrhodes-gm` | A 1977 Stage 73 sampled directly from the harp. One dynamic, with sustain loops. |
| [Trinidad steel pan](previews/jsteel.mp3) | `jsteel sardin-music-box` | Play a roll on C4, then try the same motif two octaves up on the [music box](previews/sardin-music-box.mp3). |
| [Analog drums](previews/drumbrute.mp3) | `drumbrute dagu` | Compare the rotating Arturia pads with the [Chinese dagu](previews/dagu.mp3) center and rim strikes. |
| [Vocal percussion](previews/producer-mouth.mp3) | `producer-mouth producer-spanish` | Play the mouth kit with kick on 36 and snare on 38. Add [Spanish calls](previews/producer-spanish.mp3) from a second channel. |
| [Analog pads](previews/a4-grit.mp3) | `a4-grit cs30-strings cs30-ominous` | Hold a chord on the Analog Four. Compare the [Yamaha strings](previews/cs30-strings.mp3) and [darker pad](previews/cs30-ominous.mp3). |

## Second collection · 4,293 sounds

Play the same phrase on a [Steinway B](previews/vcsl.mp3) and a [Kawai grand](previews/vcsl-kawai.mp3), then hear a [Mustel celesta](previews/mustel.mp3), [sung legato](previews/legato-vocal.mp3) or a [Roland SH-2](previews/sh2.mp3). Select a pack title to see its extra auditions and source notes.

[What's covered and what's still missing](GAPS.md) · [How we checked each source](PROVENANCE.md)

## Take a listen

[Download the repository](https://github.com/iamkaf/music-library/archive/refs/heads/main.zip) or clone it. From the project folder, run this with Python 3.10 or newer.

```sh
python3 library.py browse
```

The listening room opens in your browser. Play a preview, filter by family, then click a title to see the source, download size and install command. All 139 previews play offline. No account, API key, analytics or audio plug-in required to listen.

## Play something now

The four instruments below ship in the repository. Open an SFZ in a sampler such as [sfizz](https://sfz.tools/sfizz/) or drag the individual WAVs into a project. Keep each SFZ beside its samples folder.

| Instrument | Sound | 24-bit / 48 kHz | Listen |
| --- | --- | ---: | --- |
| [Amber Tines](instruments/amber-tines) | Play softly for felt and bell tones. Dig in for pickup bark. | 39 WAVs | [Solo](previews/amber-tines.mp3) |
| [Cloud Glass](instruments/cloud-glass) | Two mallet weights and a pair of ringing glass resonances. | 26 WAVs | [Solo](previews/cloud-glass.mp3) |
| [Slow Tide](instruments/slow-tide) | A wide stereo pad with seamless loops. Hold a chord through the change. | 9 WAVs | [Solo](previews/slow-tide.mp3) |
| [Daybreak](instruments/daybreak) | 22 drums, three velocity layers and three alternate hits per layer. | 198 WAVs | [Kit](previews/daybreak.mp3) |

**Afterglow** is twelve bars in D major at 94 BPM. The bass line and chords are both Amber Tines. Listen for Cloud Glass answering over the last beat of the bar. [Open the arrangement](tools/showcase.py) or [inspect the inputs](previews.json).

## Download the samples from GitHub

The [CC0 sample release](https://github.com/iamkaf/music-library/releases/tag/samples-a6e5e9f9a048) includes all 125 packs as ready-to-play ZIPs. Each pack has a license and a `provenance.json` receipt. You can use the WAV, FLAC and SFZ files offline without installing Python.

1. Find a pack ID in the [catalog](CATALOG.md). For the French harpsichord, use `vcsl`.
2. Download all ZIPs beginning with the ID followed by `--`. For example, `vcsl--01-of-02` means the first of two ZIPs.
3. Extract the ZIPs into the same directory. Keep the SFZ files and their samples together.

To fetch and verify the entire collection with GitHub CLI on Linux, start in an empty directory. Allow about 50 GiB for the ZIPs and their extracted contents together.

```sh
gh release download samples-a6e5e9f9a048 --repo iamkaf/music-library
sha256sum -c SHA256SUMS && for file in *.zip; do unzip -q "$file" || exit 1; done
```

## Expand the studio

By default, `get` downloads verified ZIPs from this project's GitHub release. Python 3.10 or newer is all you need. The four bundled instruments and [DrumBrute](archives/drumbrute.zip) work offline. The other 120 packs total 25.57 GB of downloads. The installer keeps only one temporary ZIP at a time.

```sh
python3 library.py list cello
python3 library.py get bigcat-cello meta-piano
python3 library.py verify
```

Use `--upstream` to download directly from the original publishers. For example, `python3 library.py get --upstream bigcat-cello` uses the original cello archive. The installer only switches sources when you ask it to. Both paths check every file against the same inventory.

Only original 7z archives require an extra reader. To install one from its publisher, run these commands in a virtual environment.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 library.py get --upstream freepats-classical-guitar freepats-upright-kw
```

In Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1`. You can use `py` in place of `python3`.

| For this sound | Try these together | Why |
| --- | --- | --- |
| Small hours | `meta-piano sneakybass swirly-drums` | Felt upright, quiet pizzicato and brushes leave space for a vocal. |
| A chamber score | `vsco-2-ce` | Start with Harp.sfz, FluteSusVib.sfz and SViolinVib.sfz. |
| A small download | `freepats-kalimba cowsynth` | Thumb piano and a decidedly unusual synth for under 30 MB. |
| A game town at dusk | `freepats-tenor-ukulele freepats-accordion freepats-water-glasses` | Plucked strings and reeds carry the tune. Glass doubles the last note. |

`get all` installs everything. Repeating a command verifies existing packs and continues with missing ones. Use `python3 library.py --root "/path/to/Samples" get meta-piano` for a different destination. Otherwise, look under `Library/<pack-id>/`. To use an original publisher archive on disk, pass `--archive path/to/pack.zip` after a single pack ID. This option and `--upstream` are mutually exclusive.

### New sessions

| Start here | Install with `python3 library.py get` | What to listen for |
| --- | --- | --- |
| [Keys and mallets](previews/vcsl-harpsichord.mp3) | `vcsl mustel` | Four harpsichords, two grands, a Renaissance organ, celesta and bowed or struck vibraphone. |
| [Voices](previews/producer-voices.mp3) | `legato-vocal producer-voices xsxb` | Sung transitions, tempo-sorted phrases, vowels and beatbox. |
| [Electronic rhythm](previews/stargate-originals.mp3) | `stargate-originals clipabay-kit libre-sample-pack body-percussion` | Five synthetic kits, alternate claps, vinyl noise and sweeps. |
| [Strings and reeds](previews/sitar-and-strings.mp3) | `sitar-and-strings ganjo aliexpress-erhu panflute` | Sitar, erhu, six-string banjo, bamboo panpipes, pizzicato and tremolo. |
| [Analog synth](previews/sh2.mp3) | `sh2` | Switch patches with MIDI 24 through 27. The fourth patch has four dynamics. |
| [Field recordings](previews/storm-arwen.mp3) | `storm-arwen window-rain the-shop black-lodge-metal cherry-presses` | Rain, wind, fridge hum, metal impacts and keypresses. |

New maps from this project appear in the installed pack's top folder. Original publisher maps keep their original paths. All selected audio remains available separately.

## Where did this sound come from?

The answer should survive a folder move, a rename and a hard drive full of files called `snare-final.wav`.

```sh
python3 library.py trace previews/afterglow.mp3
python3 library.py trace instruments/daybreak/samples/38-snare-v080-r1.wav
```

To keep a receipt for a release, supply the untouched inputs you used, the rendered file and your processing notes.

```sh
python3 library.py trace kick.wav glass.flac --render song.wav \
  --process "Pitched the glass down five semitones and layered the kick" \
  > song.sources.json
```

The receipt records file hashes, every matching source, license evidence, the catalog fingerprint and the output hash. Unknown inputs give a nonzero exit code and `complete: false`. A match requires identical bytes. A mix cannot reveal its sources automatically. Keep the originals or their receipts before editing.

[Read the provenance model](PROVENANCE.md) · [Machine-readable catalog](catalog.json) · [Per-file inventories](origins)

## The people behind the sounds

| Source | Packs | Audio files |
| --- | ---: | ---: |
| [Karoryfer Samples and collaborators](https://shop.karoryfer.com/pages/free-samples) | 34 | 42,683 |
| [Versilian Studios · VSCO 2 Community Edition](https://versilian-studios.com/vsco-community/) | 1 | 3,168 |
| [FreePats and contributors](https://freepats.zenvoid.org/) | 52 | 2,087 |
| [Meta Creative Audio](https://github.com/facebookincubator/Meta-open-sound) | 3 | 1,075 |
| [Music Library Originals](instruments) | 4 | 272 |

The table covers the first collection. See [the search log](GAPS.md) for the next 31 packs, including Neil Bickford, Versilian, Karoryfer, Producer Space, Richard Taylor and independent field recordists. The [complete list](CATALOG.md) links every pack to its licensing evidence.

The recordings, editing and mapping behind these instruments took real work. Credit is welcome. The [CC0 dedication](https://creativecommons.org/publicdomain/zero/1.0/) allows commercial use, modification and redistribution without a required credit line, to the extent the rights holder can waive those rights. Other rights such as trademarks and publicity can still apply.

This project dedicates its original sounds, demos, code and catalog to CC0. Publishers retain their own provenance and license statements. The installer selects only cataloged WAV, FLAC and SFZ files. Artwork, Kontakt programs, branded interfaces and other archive extras stay outside the collection. Some vendor-specific controls need the publisher's full edition. See [scope and exceptions](PROVENANCE.md).

**Have a sound only you can record?** [Start with a single clean note.](CONTRIBUTING.md)
