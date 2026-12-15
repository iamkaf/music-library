import hashlib
import json
import re
import shutil
import tempfile
import unittest
import wave
import zipfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import library as lib


class CatalogTests(unittest.TestCase):
    def test_every_source(self):
        rows = lib.read("catalog.json")
        self.assertEqual(len(rows), len(lib.catalog()))
        for pack in rows:
            with self.subTest(pack=pack["id"]):
                self.assertRegex(pack["id"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
                self.assertEqual(pack["license"], "CC0-1.0")
                self.assertTrue(
                    pack["creator"] and pack["reviewed"] and pack["instruments"]
                )
                entries = lib.inventory(pack)
                for sha in entries.values():
                    self.assertRegex(sha, "^[0-9a-f]{64}$")
                counts = Counter(Path(f).suffix.lower() for f in entries)
                for fmt in ["wav", "flac", "sfz"]:
                    self.assertEqual(counts["." + fmt], pack[fmt + "Count"])
                self.assertGreater(counts[".wav"] + counts[".flac"], 0)
                if pack["format"] != "bundled":
                    for url in ["homepage", "evidence"]:
                        self.assertTrue(pack[url].startswith("https://"))
                    if pack["format"] == "files":
                        for url in pack["downloads"].values():
                            self.assertTrue(url.startswith("https://"))
                    else:
                        self.assertTrue(pack["url"].startswith("https://"))
                        self.assertRegex(pack["sha256"], "^[0-9a-f]{64}$")
                    if not pack.get("licenseFiles"):
                        self.assertRegex(pack["evidencePageSha256"], "^[0-9a-f]{64}$")
                        self.assertTrue(pack["rightsNote"])
                    for f in pack.get("localMaps", {}):
                        sfz = (lib.BASE / "maps" / f).read_text()
                        samples = re.findall(r"\bsample=([^\r\n]+)", sfz)
                        self.assertTrue(samples)
                        for name in samples:
                            self.assertIn(name.strip(), entries)
                    self.assertGreater(pack["bytes"], 0)

    def test_previews_and_offline_audio(self):
        with tempfile.TemporaryDirectory() as root:
            lib.audit(lib.catalog(), Path(root), [])
        for clip in lib.read("previews.json").values():
            self.assertGreater(clip["seconds"], 0)
            self.assertEqual(len(clip["waveform"]), 144)
            self.assertTrue(all(0 <= v <= 100 for v in clip["waveform"]))

    def test_mappings_and_waves(self):
        for path in (lib.BASE / "instruments").glob("*/pack.json"):
            spec = lib.read(path)
            sfz = (path.parent / (spec["id"] + ".sfz")).read_text()
            refs = set(re.findall(r"\bsample=([^\s]+)", sfz))
            self.assertEqual(refs, {s["file"] for s in spec["samples"]})
            for row in spec["samples"]:
                with wave.open(str(path.parent / row["file"])) as audio:
                    self.assertEqual(audio.getframerate(), 48000)
                    self.assertEqual(audio.getsampwidth(), 3)
                    self.assertLessEqual(row.get("loopEnd", 0), audio.getnframes())
                    self.assertGreater(audio.getnframes(), 0)

    def test_renamed_modified_and_preview(self):
        with tempfile.TemporaryDirectory() as temp:
            new = Path(temp) / "renamed.wav"
            shutil.copy(
                next((lib.BASE / "instruments/daybreak/samples").glob("*.wav")), new
            )
            unknown = Path(temp) / "unknown.wav"
            unknown.write_bytes(new.read_bytes() + b"changed")
            result, missing = lib.trace(
                [new, unknown, lib.BASE / "previews/afterglow.mp3"], lib.catalog()
            )
            self.assertTrue(missing)
            self.assertEqual(result["files"][0]["matches"][0]["pack"], "daybreak")
            self.assertEqual(result["files"][1]["matches"], [])
            self.assertEqual(len(result["sources"]), 4)

    def test_exclusion_and_atomic_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "pack.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("kit/1.wav", b"tone")
                z.writestr("kit/photo.jpg", b"artwork")
                z.writestr("kit/extra.nki", b"script")
            pack = {
                "id": "kit",
                "format": "zip",
                "sha256": lib.digest(archive),
                "bytes": archive.stat().st_size,
            }
            files = {"kit/1.wav": hashlib.sha256(b"tone").hexdigest()}
            with patch.object(lib, "inventory", return_value=files):
                with self.assertRaises(ValueError):
                    lib.install(dict(pack, sha256="0" * 64), root, archive)
                self.assertFalse((root / "kit").exists())
                dest = lib.install(pack, root, archive)
                self.assertEqual(list((dest / "kit").iterdir()), [dest / "kit/1.wav"])
                self.assertEqual(
                    json.loads((dest / "provenance.json").read_text())["files"], files
                )
                (dest / "kit/1.wav").write_bytes(b"edit")
                with self.assertRaises(ValueError):
                    lib.install(pack, root, archive)
                self.assertEqual((dest / "kit/1.wav").read_bytes(), b"edit")

    def test_per_file_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pack = {
                "id": "direct",
                "format": "files",
                "bytes": 4,
                "downloads": {"a.wav": "https://example.org/a.wav"},
            }
            files = {"a.wav": hashlib.sha256(b"good").hexdigest()}
            with (
                patch.object(lib, "inventory", return_value=files),
                patch.object(
                    lib,
                    "download",
                    side_effect=lambda rec, path: path.write_bytes(b"fake"),
                ),
            ):
                with self.assertRaises(ValueError):
                    lib.install(pack, root)
                self.assertFalse((root / "direct").exists())

    def test_reject_invalid_paths(self):
        for name in [
            "../a.wav",
            "/b.flac",
            "C:/file.wav",
            "a/../b.sfz",
            "a\\b.wav",
            "photo.jpg",
        ]:
            with self.assertRaises(ValueError):
                lib.member(name)

    def test_hardware_ranges(self):
        from io import BytesIO

        from zip_range import extract_range

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "test.zip"
            with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr("kit/first.wav", b"first")
                z.writestr("kit/second.wav", b"second")
                stop = z.start_dir
            segment = archive.read_bytes()[:stop]
            start = 2048
            spec = {
                "format": "zip-range",
                "rangeStart": start,
                "bytes": stop,
                "partSize": 9000,
                "title": "sample",
                "url": "https://example.org/split.zip.001",
            }

            def response(status, header):
                r = BytesIO(segment)
                r.geturl = lambda: spec["url"]
                r.status = status
                r.headers = {"Content-Range": header}
                return r

            with patch.object(
                lib,
                "urlopen",
                return_value=response(206, f"bytes {start}-{start + stop - 1}/9000"),
            ) as req:
                lib.download(spec, root / "part")
                self.assertEqual(
                    req.call_args.args[0].get_header("Range"),
                    f"bytes={start}-{start + stop - 1}",
                )
            files = ["kit/first.wav", "kit/second.wav"]
            extract_range(root / "part", files, root / "good")
            self.assertEqual((root / "good" / files[1]).read_bytes(), b"second")
            for status in (200, 206):
                with (
                    patch.object(
                        lib, "urlopen", return_value=response(status, "bytes 2-8/9000")
                    ),
                    self.assertRaises(ValueError),
                ):
                    lib.download(spec, root / str(status))
            (root / "part").write_bytes(segment[:-1])
            with self.assertRaises(ValueError):
                extract_range(root / "part", files, root / "bad")

    def test_included_drum_machine_and_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            packs = lib.catalog()
            with patch.object(
                lib, "download", side_effect=AssertionError("unexpected download")
            ):
                loc = lib.install(packs["drumbrute"], root)
            path = loc / "provenance.json"
            rec = json.loads(path.read_bytes())
            self.assertEqual(rec["files"], lib.inventory(packs["drumbrute"]))
            result, missing = lib.trace(
                [loc / "drumbrute.sfz", lib.BASE / "previews/porch-light.mp3"], packs
            )
            self.assertFalse(missing)
            self.assertEqual(
                set(result["sources"]),
                {"drumbrute", "spectmorph-voices", "jrhodes-gm", "sardin-music-box"},
            )
            rec["transformation"] = "edited"
            path.write_text(json.dumps(rec))
            with self.assertRaisesRegex(ValueError, "Local receipt changed"):
                lib.audit(packs, root, ["drumbrute"])

    def test_direct_size_budget(self):
        files = {"1.wav": b"A", "2.wav": b"BB"}
        inventory = {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}
        pack = {
            "id": "direct",
            "format": "files",
            "downloads": {k: "https://example.org/" + k for k in files},
            "fileBytes": {k: len(v) for k, v in files.items()},
            "bytes": 3,
        }
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(lib, "inventory", return_value=inventory),
            patch.object(
                lib, "download", side_effect=lambda rec, p: p.write_bytes(files[p.name])
            ),
        ):
            with self.assertRaises(ValueError):
                lib.install(dict(pack, bytes=4), Path(tmp))
            lib.check_files(lib.install(pack, Path(tmp)), inventory)

    def test_steel_pan_velocity_coverage(self):
        zones = {}
        for line in (lib.BASE / "maps/jsteel.sfz").read_text().splitlines():
            values = dict(re.findall(r"(\w+)=([.\d]+)", line))
            if line.startswith("<group>"):
                band = (int(values["lovel"]), int(values["hivel"]))
            if line.startswith("<region>"):
                spans = zones.setdefault((int(values["key"]), band), [])
                spans.append(
                    (float(values.get("lorand", 0)), float(values.get("hirand", 1)))
                )
        for key in range(60, 84):
            bands = sorted(b for pitch, b in zones if pitch == key)
            self.assertEqual(len(bands), 5)
            self.assertEqual(
                [v for a, b in bands for v in range(a, b + 1)], list(range(1, 128))
            )
        for spans in zones.values():
            self.assertEqual(
                [0] + [end for start, end in sorted(spans)],
                [start for start, end in sorted(spans)] + [1],
            )
        self.assertEqual(sum(len(x) > 1 for x in zones.values()), 109)
