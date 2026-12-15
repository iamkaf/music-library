# Record something we cannot find anywhere else

See [the most wanted instruments](GAPS.md). A great first contribution could be a set of choir vowels, a few dynamics from a Rhodes, or an instrument from your part of the world. A small, carefully documented set is welcome.

## Send a recording

Open an issue with a link to the original lossless files, a short dry audition and the information below. A pull request is welcome if you already have a playable instrument. You can contribute recordings without writing code.

```text
Instrument and technique
Creator and performer credits
Recording date and equipment, if known
Source or original release URL
CC0 1.0 declaration or publisher evidence
Recording and editing history
Pitch or MIDI key, velocity and take number
Known noise, gaps or limitations
```

For your own work, confirm that you control the rights, have the performers' permission and dedicate the submitted material under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). A third-party submission needs an explicit CC0 statement covering those exact samples. A free download, a royalty-free instrument or permission to release finished songs is insufficient. Leave commercial presets, backing tracks and separately licensed artwork out.

## What makes a take useful?

- Keep the original sample rate and resolution. Prefer 24-bit WAV or lossless FLAC for new recordings. Converting MP3 to WAV cannot recover lost detail.
- Leave headroom and preserve the start of the attack, natural decay and room tone. Tell us about denoising, tuning, compression or other processing.
- For multisamples, keep the microphones and gain consistent. Record soft and hard takes and alternate strikes when the instrument benefits from them. Preserve their relative levels.
- Give every file a stable, descriptive name such as `mandolin-G3-v080-r2.wav`. Use MIDI 60 for middle C. Check loops across the seam and listen for clicks, hum, clipped peaks and unintended voices.

## Add a complete pack

For individual downloads, extracted SoundFont audio or supplemental maps, follow the [provenance examples](PROVENANCE.md#second-collection--special-cases). Record every transformation and hash both inputs and outputs.

1. Choose a stable lowercase ID and a versioned HTTPS archive or direct download. Keep large upstream archives out of Git. Record the archive size and SHA-256, the author, the notice paths, the license URL and review date in [catalog.json](catalog.json).
2. Inventory the selected WAV, FLAC and SFZ files in `origins/<id>.json`, mapping exact archive paths to SHA-256 hashes of the file bytes. Record the final inventory file hash in the catalog. Keep duplicate names in their original directories. Confirm case-sensitive SFZ references work.
3. Render a short original audition from those files. Include `previews/<id>.mp3` and a [preview record](previews.json) with its process, exact inputs, output hash, duration and 144 waveform levels from 0 to 100. Keep the performance and arrangement CC0 too.
4. Run the checks below. Install the pack into a fresh folder, load the SFZ and check dynamics, releases and round robins. Describe what you actually tested and any sampler-specific behavior. Update the README totals if they changed.

```sh
python3 tools/catalog.py
python3 -m unittest discover -s tests -v
python3 library.py --root dist/test get YOUR-PACK-ID
python3 library.py --root dist/test verify YOUR-PACK-ID
python3 library.py browse
```

## Found a rights issue or broken sample?

Open an issue with the pack ID, filename, evidence link and what looks wrong. Include the file hash if you have it. Please keep private contracts and personal contact details out of public issues.
