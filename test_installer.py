"""Offline installer tests using the included DrumBrute archive."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import library
import mirror


class InstallerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.pack = library.catalog()["drumbrute"].copy()
        self.archive = library.BASE / self.pack.pop("includedArchive")
        self.pack["url"] = "https://example.org/original.zip"

    def test_sources(self):
        original = library.install(self.pack, self.root / "archive", self.archive)
        with patch("library.download") as fetch:
            fetch.side_effect = lambda p, path: shutil.copyfile(self.archive, path)
            installed = library.install(self.pack, self.root / "upstream", upstream=True)
            self.assertEqual(fetch.call_args.args[0]["url"], self.pack["url"])
            self.assertEqual((original / "provenance.json").read_bytes(),
                             (installed / "provenance.json").read_bytes())

    def test_multipart(self):
        key = self.pack["id"]
        source = library.catalog()[key]
        parts = list(mirror.package(source, self.root, limit=400_000))
        self.assertGreater(len(parts), 1)
        remote = {p.name: {"state": "uploaded", "digest": "sha256:" + sha,
                           "size": p.stat().st_size} for p, sha in parts}
        index = mirror.release_index(remote, [key])
        urls = []

        def fetch(part, path):
            urls.append(part["url"])
            shutil.copyfile(self.root / part["url"].split("/")[-1], path)

        # The publisher's archive type must not affect the release path.
        self.pack["format"] = "7z"
        dest = self.root / "release"
        with patch("library.release", return_value=index), patch("library.download", fetch):
            folder = library.install(self.pack, dest)
            library.check_files(folder, library.inventory(self.pack))
            self.assertEqual(json.loads((folder / "provenance.json").read_bytes()),
                             library.receipt_for(self.pack, library.inventory(self.pack)))
            library.install(self.pack, dest)
            base = f"https://github.com/{mirror.REPO}/releases/download/{mirror.TAG}"
            self.assertEqual(urls, [f"{base}/{path.name}" for path, _ in parts])
            index["packs"][key][-1]["sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "Release ZIP"):
                library.install(self.pack, self.root / "corrupt")
            self.assertFalse(list((self.root / "corrupt").iterdir()))
            index["packs"][key].pop()
            with self.assertRaisesRegex(ValueError, "Release missing"):
                library.install(self.pack, self.root / "incomplete")
            self.assertFalse(list((self.root / "incomplete").iterdir()))

    def test_release_index(self):
        index = library.release()
        self.assertEqual(index["tag"], mirror.TAG)
        self.assertEqual(set(index["packs"]), set(library.catalog()))
        for key, parts in index["packs"].items():
            self.assertTrue(parts)
            for i, part in enumerate(parts, 1):
                self.assertEqual(part["name"],
                                 f"{key}--{i:02}-of-{len(parts):02}--{part['sha256'][:16]}.zip")
                self.assertRegex(part["sha256"], r"^[a-f0-9]{64}$")
                self.assertTrue(0 < part["bytes"] < 2**31)


if __name__ == "__main__":
    unittest.main()
