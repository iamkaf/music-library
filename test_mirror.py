"""Offline release checks. Run with python3 -m unittest test_mirror."""

import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import library
import mirror


class MirrorTest(unittest.TestCase):
    def test_partition(self):
        packs = library.catalog()
        assigned = [p["id"] for group in mirror.assign(packs) for p in group]
        self.assertCountEqual(assigned, list(packs))

    def test_round_trip(self):
        pack = library.catalog()["drumbrute"]
        entries = library.inventory(pack)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            restored = work / "restored"
            parts = list(mirror.package(pack, work, limit=400_000))
            self.assertGreater(len(parts), 1)
            remote = {}
            for path, sha in parts:
                self.assertEqual(library.digest(path), sha)
                with zipfile.ZipFile(path) as z:
                    z.extractall(restored)
                remote[path.name] = {"state": "uploaded", "digest": "sha256:" + sha}
            folder = restored / pack["id"]
            files = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
            self.assertEqual(files, set(entries) | {"provenance.json", "LICENSE"})
            library.check_files(folder, entries)
            self.assertEqual((folder / "LICENSE").read_bytes(), library.load("LICENSE"))
            receipt = json.loads((folder / "provenance.json").read_bytes())
            self.assertEqual(receipt, library.receipt_for(pack, entries))
            self.assertEqual(parts, list(mirror.package(pack, work, limit=400_000)))
            self.assertTrue(mirror.complete("drumbrute", remote))
            name, asset = remote.popitem()
            self.assertFalse(mirror.complete("drumbrute", remote))
            remote[name] = dict(asset, digest="sha256:" + "0" * 64)
            self.assertFalse(mirror.complete("drumbrute", remote))
            with patch.object(mirror, "assets", return_value=remote):
                with self.assertRaises(RuntimeError):
                    mirror.publish(1, {"drumbrute": pack})

    def test_only_cc0(self):
        pack = dict(library.catalog()["drumbrute"], license="unknown")
        with self.assertRaises(ValueError):
            next(mirror.package(pack, Path(".")))


if __name__ == "__main__":
    unittest.main()
