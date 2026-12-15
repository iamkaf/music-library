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
                    for url in ["url", "homepage", "evidence"]:
                        self.assertTrue(pack[url].startswith("https://"))
                    self.assertRegex(pack["sha256"], "^[0-9a-f]{64}$")
                    self.assertTrue(pack["licenseFiles"])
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
            pack = dict(
                id="kit",
                format="zip",
                sha256=lib.digest(archive),
                bytes=archive.stat().st_size,
            )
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
