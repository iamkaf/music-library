# A receipt for every sound

The unit of identity is the original file, hashed with SHA-256. On 15 December 2026 we checked the initial 90 archives, four bundled instruments and 19 additions. The totals include 80 repeated audio files by hash. Two differently encoded copies of one performance can still have different hashes.

## Follow a sample

1. Run `python3 library.py trace path/to/file.wav`. Even if the file was renamed, the command returns every identical catalog entry. For a demo it returns the input list and the processing description.
2. Find the pack in [catalog.json](catalog.json). Each entry names its creator, instrument families, evidence, review date, original home and inventory hash. Archive records include the exact download URL, byte length, archive hash and license evidence. Direct-file and SoundFont records use the checks below. The source of a generated instrument is its synthesis program, versioned parameters and recorded environment.
3. Open `origins/<id>.json`. Each key is a selected member or output path. Each value is its SHA-256. The localMaps field separately lists the hashes of supplementary SFZ programs.
4. By default, the installer uses the GitHub release pinned in [release.json](release.json). Each ZIP has its own byte count and SHA-256. With `get --upstream`, the installer uses the source records in `catalog.json`. The installer checks download length and digest before extraction, then validates every extracted file against that inventory in a temporary directory. Only a complete pack moves into place. Each external installation includes a portable `provenance.json` with the catalog record and the entire member inventory.
5. Save a copy of the project receipt with your session. For a long-lived release, also keep the original archive, the repository commit and a copy of the publisher's terms from the day you downloaded it. The URLs belong to the publishers and can change.

`evidencePageSha256` fingerprints the page body retrieved at review time. A publisher changing a footer can change this hash. `licenseFileSha256` refers to the first archived license file, or the local LICENSE for an original. `noticeHashes` binds individual notice paths to their hashes. These identifiers supplement the review links. A digest alone cannot prove rights ownership or reconstruct a vanished page.

## What the scope covers

- [Karoryfer](https://shop.karoryfer.com/pages/free-samples) explicitly applies CC0 to the free sample collections, superseding some older archive notices. Marie Ork is excluded. The standalone 272 Merry Orks recordings are a separate release. The cello's Kontakt scripts and other vendor-specific software are excluded.
- [Meta](https://github.com/facebookincubator/Meta-open-sound) releases the piano, nylon guitar and steel guitar as CC0. The separately licensed Oculus effects collection is excluded.
- [FreePats](https://freepats.zenvoid.org/) uses different licenses across releases. Review the individual bank link. World Percussion's photograph has a separate attribution requirement and stays outside the installation.
- [VSCO 2 CE](https://versilian-studios.com/vsco-community/) is pinned to its [SFZ revision](https://github.com/sgossner/VSCO-2-CE/tree/6dd651d55dde97fd4028699be9d4481f26917891). A repackaged ZIP with changed bytes fails verification, even if it contains the same music.
- The original instruments come from deterministic synthesis. The [score for Afterglow](tools/showcase.py) only reads samples in those four packs. [Preview records](previews.json) document individual sample paths, hashes, processing and MP3 output hashes. Waveforms and durations are for display.

The [CC0 deed](https://creativecommons.org/publicdomain/zero/1.0/) explains what the dedication covers and its limitations. Publisher statements establish the basis for inclusion. They are not an independent chain-of-title investigation.

## Second collection · special cases

- **Versilian.** [VCSL](https://github.com/sgossner/VCSL/tree/dfcf4a4918771eee884b96ad4493de82ef84daf6) has a single 4.05 GB upstream archive. The installer extracts only 1,845 distinct recordings and 76 SFZ files. All selected SFZ paths resolve. The two piano auditions use the same phrase. The Steinway has 42 sampled attack pitches at three strengths per pedal state. The Kawai uses 38 pitches, with four strengths at 29 of them. Both maps cover 88 keys by transposition.
- **Producer Space.** [Publisher license](https://producerspace.com/license) · [original upload](https://archive.org/details/producer-space-cc0-sample-library) · [pinned mirror](https://github.com/neshanjo/strudel-producer-space-samples/tree/a117eab0fb5d52872a158ae28dbc23544d664f0f). All 755 selected mirror WAVs matched the original WAVs by SHA-256. The catalog records both paths and the original metadata digest. The 18 project SFZ banks trigger cuts from MIDI 24.
- **Mustel celesta.** The [author's license](https://gitlab.com/echoparallax/a-sampled-celesta/-/blob/934c7fd6ab414668dcb7acf391745337bc6c426a/LICENSE) covers the audio and presets. The bank also includes an embedded CC0 declaration. After verifying the entire SF2, [the reader](soundfont.py) interleaves its 52 linked PCM pairs into lossless stereo WAV files. The catalog retains both zero-based header IDs, sample names, pitches, frame counts and the conversion description. Each output gets its own hash. The library map spans C4–C8 with the original 48 pitches and F5 transposed from E5. Creak, key release and pedals sit on MIDI 36, 38, 40 and 41.
- **Roland SH-2.** [Freesound's release announcement](https://blog.freesound.org/?p=565) and the individual Freesound records document CC0. The original WAVs come from [the creator's public-domain distribution](https://github.com/publicsamples/Roland-SH-2). For each take the checks covered creator, unique filename, patch, rate, bit depth, channels, duration and the actual preview signal. Full-waveform correlation exceeded 0.9993 at zero lag. Freesound requires login for the full files, so there is no byte comparison to that host. The downloaded WAVs have independent SHA-256 hashes. Each Freesound evidence URL and comparison result is in the catalog.
- **Mixed upstream releases.** The Discord GM bank publishes per-instrument terms. Only the CC0 sitar and two string mixes and their audio dependencies are selected. The tutorial release of Hadzi-Fia covers only one singer's A vowel. The remainder of the commercial library is outside scope. The XSXB selection includes the artist's human voice and beatbox plus a CC0 guzheng. The catalog links their upstream evidence.
- **Direct downloads.** Window rain and Storm Arwen are individual lossless files. The installer checks the aggregate length and each file digest. The evidence page is separate from the audio file.
- **Local mapping.** [Supplementary maps](maps) carry this project's CC0 dedication and are hashed separately from publisher content. They are copied only after the audio passes verification. The optional Ganjo map compensates tuning on 58 mapped plucks without changing any audio. Its audition uses the original tuning. The pan flute map replaces invalid source ranges and loops. The Libre starter map exposes 96 of 224 selected sounds. A map can leave raw takes unmapped.

## Third collection · recordings and conversions

The 12 additions have 940 audio hashes absent from the first two collections. [Coverage and exclusions](GAPS.md) lists the remaining requests. A different hash proves that two files differ. It cannot prove that they capture different performances.

- **Rhodes.** [Jeff Learman’s confirmation](https://github.com/sfzinstruments/Discord-SFZ-GM-Bank/issues/10#issuecomment-3347388146) applies specifically to the GM subset. Its 15 mono WAVs match the [contributor’s revision](https://github.com/sfzinstruments/Discord-SFZ-GM-Bank/commit/05d5ed8befa042fd9d99a6d159dfc3673d3f8edc) byte for byte. The installer uses the same pinned Discord GM archive as the sitar pack, with a separate selection and inventory.
- **Voices.** [SpectMorph](https://github.com/swesterfeld/spectmorph-instruments/tree/08eba76eadfdc16ded3209f65d3890bf1a2b8c0c#origin-of-the-samples--copyrights) identifies the eight CC0 vowel sets by singer. The blends use individual recordings with mapped tuning, levels, onsets and loops. [Voice Oohs](https://github.com/NeoSoundFonts/SimonePiervergili-VoiceOohs/tree/19f6734cd4b10a767d3cd463d9517eb797dcabff) provides three takes on each of B2, G3, D4 and A4. The sampler map limits transposition and loops the sustained vowels before their abrupt ends.
- **Vocal cuts.** Each of the 60 Spanish calls and 119 mouth sounds comes directly from [Producer Space’s original upload](https://archive.org/details/producer-space-cc0-sample-library). Length, MD5 and SHA-1 matched the uploader’s index. The catalog pins SHA-256 separately for every WAV. We skipped the air, breath and shushing sets and a take with a strong discontinuity at its start. The installer uses four parallel transfers where per-file sizes are available.
- **DrumBrute.** [BREADMACHINE](https://breadmachine.itch.io/samples-drumbrute-impact) identifies the hardware recording and license on the asset page. The publisher uses temporary download links, so the [unaltered 2.54 MB ZIP](archives/drumbrute.zip) is included. The source URL leads to that page. The installer validates the local archive and all 44 extracted files. The two SFZ maps have their own hashes.
- **Steel pan.** The [first edition](https://github.com/jlearman/jSteelDrum1/blob/8f37bc7472d89ce3f7ca53265794466ab0cbf23e/LICENSE) explicitly specifies CC0. Selection excludes the high extension, four weak or unstable strikes and 33 near-duplicates. We aligned same-pitch pairs by left-channel correlation. We filtered pairs above 0.997 in the left channel, aligned right channel and first 1,000 aligned stereo frames, preserving the sparsest zones first. Some strong strikes reach full scale briefly. The map balances levels and tunes each attack without rewriting the FLACs.
- **Music box.** [Joseph Sardin](https://bigsoundbank.com/licenses.html) supplies individual CC0 listings and embedded CC0 metadata on 15 original 48 kHz Broadcast WAVs. The mapping starts at MIDI 68, corrects tuning and fills the chromatic gaps between tines.
- **Dagu.** The [Valeria Dagu release](https://github.com/funtasiaaudio/Valeria-Dagu/releases/tag/v1.0.0) documents the raw patch and its eight [Freesound originals](https://freesound.org/people/sazanami12/packs/45781/). The [reader](fantasia.py) validates zone names and frame counts, interleaves planar stereo and verifies exact 16-bit representation before writing PCM WAVs. The SFZ skips the first 10,920 frames of room tone. Each restored recording matches both channels of its Freesound preview at zero lag, with correlation above 0.9992.
- **Analog pads.** The [Yamaha](https://github.com/publicsamples/Yamaha-CS30L) and [Elektron](https://github.com/publicsamples/Elektron-Analog-4) releases are split archives. Each catalog record contains the part URL, complete part size, starting byte, selected byte count and SHA-256 of that exact range. The server must honor HTTPS range requests. The [reader](zip_range.py) checks each entry name, length and CRC before the installer verifies its SHA-256. All 110 WAVs matched the creator’s individual CC0 listings and corresponding preview signals at zero lag above 0.9995 correlation. Yamaha’s Freesound listings describe AIFF. Freesound requires a login for original files, so these and the dagu comparisons establish waveform correspondence only. The SHA-256 values apply to the actual release inputs and installed files.

### Recreate Porch Light

Install NumPy, SciPy, SoundFile and FFmpeg for this optional render. Run from the repository root.

```sh
python3 library.py get jrhodes-gm sardin-music-box spectmorph-voices drumbrute
python3 tools/porch_light.py Library porch-light.mp3 > inputs.json
python3 library.py trace previews/porch-light.mp3
```

The [score](tools/porch_light.py) checks each of its 45 input hashes before rendering. [The preview record](previews.json) binds those files, the score and the released MP3. Encoder and numerical library versions can affect independent renders.

## What verification means

```sh
python3 library.py verify
python3 -m unittest discover -s tests -v
```

The first command checks pinned inventory hashes, preview audio and inputs, the original instruments, and locally installed packs. Name one or more pack IDs to require their installation. Checks run offline. If a download changes, keep the original receipt and investigate the new upstream version before accepting any new hashes. The installer will not overwrite an edited instrument.

A song receipt binds the supplied input hashes to the supplied render and records your description. `complete` means all supplied inputs matched. It cannot determine which sounds a DAW actually played, detect an omitted input, identify samples after conversion, or authenticate the person writing the receipt. When several matches exist, keep the exact archive path with your session.

Every listed pack passed installation and file hash checks during assembly. This verifies bytes. The collection has not had an individual listening review of every take or a compatibility pass across all samplers. SFZ counts include alternate mappings and internal include files. Some raw samples are intentionally outside the playable maps. Auditions can include layering, processing and volume adjustments.

## Reproduce the originals

The reference renders used Python 3.12.16 and NumPy 2.3.5 on Linux x86-64. The demo also uses SciPy and FFmpeg. Numerical differences between platforms can affect the final bytes. These commands write to a separate folder.

```sh
python3 tools/keys.py dist/rebuild
python3 tools/percussion.py dist/rebuild
python3 tools/showcase.py dist/rebuild dist/afterglow.mp3
python3 tools/portable.py
```

The last command uses only the standard library. It packs the listening room, clips and inventories into `dist/Music-Library.html` for offline use.

## Updating the release index

After publishing a new sample release, run `python3 mirror.py index` with GitHub CLI available. It writes the release tag, asset names, sizes and digests to `release.json`. Run `python3 tools/catalog.py` to update the displayed download sizes and `python3 -m unittest test_installer test_mirror` to check the index against the catalog. Commit both generated files together.
