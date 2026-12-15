"""Publish the GitHub listening index from the source catalog."""

import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
packs = json.loads((root / "catalog.json").read_bytes())
rows = [
    "# Listening index",
    "",
    "Select a title for its MP3 or a source for license evidence. Run `python3 library.py get PACK-ID` to install. The [listening room](README.md#take-a-listen) supports playback and search without leaving the page.",
    "",
]
for family in sorted({f for p in packs for f in p["family"]}):
    rows.extend(
        [
            "## " + (family.upper() if family == "fx" else family.title()),
            "",
            "| Listen | Pack ID | Samples | Download | Source |",
            "| --- | --- | ---: | ---: | --- |",
        ]
    )
    for pack in sorted(packs, key=lambda p: p["title"].casefold()):
        if family not in pack["family"]:
            continue
        key = pack["id"]
        title = pack["title"]
        count = pack["wavCount"] + pack["flacCount"]
        size = (
            "Included"
            if pack["format"] == "bundled" or pack.get("includedArchive")
            else f"{pack['bytes'] / 1e6:,.1f} MB"
        )
        rows.append(
            f"| [{title}](previews/{key}.mp3) | `{key}` | {count:,} | {size} | [{pack['creator']}]({pack['evidence']}) |"
        )
    rows.append("")
(root / "CATALOG.md").write_text("\n".join(rows), encoding="utf-8")
