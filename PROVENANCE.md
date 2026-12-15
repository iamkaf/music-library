# A receipt for every sound

The unit of identity is the original file, hashed with SHA-256. On 15 December 2026 we checked the initial 90 archives, four bundled instruments and 19 additions. The totals include 80 repeated audio files by hash. Two differently encoded copies of one performance can still have different hashes.

## Follow a sample

1. Run `python3 library.py trace path/to/file.wav`. Even if the file was renamed, the command returns every identical catalog entry. For a demo it returns the input list and the processing description.
2. Find the pack in [catalog.json](catalog.json). Each entry names its creator, instrument families, evidence, review date, original home and inventory hash. Archive records include the exact download URL, byte length, archive hash and license evidence. Direct-file and SoundFont records use the checks below. The source of a generated instrument is its synthesis program, versioned parameters and recorded environment.
3. Open `origins/<id>.json`. Each key is a selected member or output path. Each value is its SHA-256. The localMaps field separately lists the hashes of supplementary SFZ programs.
4. The installer checks download length and digest before extraction, then validates every extracted file against that inventory in a temporary directory. Only a complete pack moves into place. Each external installation includes a portable `provenance.json` with the catalog record and the entire member inventory.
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

- **Versilian.** [VCSL](https://github.com/sgossner/VCSL/tree/dfcf4a4918771eee884b96ad4493de82ef84daf6) is a single 4.05 GB download. The installer extracts only 1,845 distinct recordings and 76 SFZ files. All selected SFZ paths resolve. The two piano auditions use the same phrase. The Steinway has 42 sampled attack pitches at three strengths per pedal state. The Kawai uses 38 pitches, with four strengths at 29 of them. Both maps cover 88 keys by transposition.
- **Producer Space.** [Publisher license](https://producerspace.com/license) · [original upload](https://archive.org/details/producer-space-cc0-sample-library) · [pinned mirror](https://github.com/neshanjo/strudel-producer-space-samples/tree/a117eab0fb5d52872a158ae28dbc23544d664f0f). All 755 selected mirror WAVs matched the original WAVs by SHA-256. The catalog records both paths and the original metadata digest. The 18 project SFZ banks trigger cuts from MIDI 24.
- **Mustel celesta.** The [author's license](https://gitlab.com/echoparallax/a-sampled-celesta/-/blob/934c7fd6ab414668dcb7acf391745337bc6c426a/LICENSE) covers the audio and presets. The bank also includes an embedded CC0 declaration. After verifying the entire SF2, [the reader](soundfont.py) interleaves its 52 linked PCM pairs into lossless stereo WAV files. The catalog retains both zero-based header IDs, sample names, pitches, frame counts and the conversion description. Each output gets its own hash. The library map spans C4–C8 with the original 48 pitches and F5 transposed from E5. Creak, key release and pedals sit on MIDI 36, 38, 40 and 41.
- **Roland SH-2.** [Freesound's release announcement](https://blog.freesound.org/?p=565) and the individual Freesound records document CC0. The original WAVs come from [the creator's public-domain distribution](https://github.com/publicsamples/Roland-SH-2). For each take the checks covered creator, unique filename, patch, rate, bit depth, channels, duration and the actual preview signal. Full-waveform correlation exceeded 0.9993 at zero lag. Freesound requires login for the full files, so there is no byte comparison to that host. The downloaded WAVs have independent SHA-256 hashes. Each Freesound evidence URL and comparison result is in the catalog.
- **Mixed upstream releases.** The Discord GM bank publishes per-instrument terms. Only the CC0 sitar and two string mixes and their audio dependencies are selected. The tutorial release of Hadzi-Fia covers only one singer's A vowel. The remainder of the commercial library is outside scope. The XSXB selection includes the artist's human voice and beatbox plus a CC0 guzheng. The catalog links their upstream evidence.
- **Direct downloads.** Window rain and Storm Arwen are individual lossless files. The installer checks the aggregate length and each file digest. The evidence page is separate from the audio file.
- **Local mapping.** [Supplementary maps](maps) carry this project's CC0 dedication and are hashed separately from publisher content. They are copied only after the audio passes verification. The optional Ganjo map compensates tuning on 58 mapped plucks without changing any audio. Its audition uses the original tuning. The pan flute map replaces invalid source ranges and loops. The Libre starter map exposes 96 of 224 selected sounds. A map can leave raw takes unmapped.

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
