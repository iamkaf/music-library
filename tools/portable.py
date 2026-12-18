"""Build the listening room as one offline HTML file with audio and inventories."""

import base64
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
html = (root / "index.html").read_text(encoding="utf-8")
assets = {}
for pattern, mime in [
    ("catalog.json", "application/json"),
    ("release.json", "application/json"),
    ("previews.json", "application/json"),
    ("origins/*.json", "application/json"),
    ("LICENSE", "text/plain"),
    ("previews/*.mp3", "audio/mpeg"),
]:
    for path in sorted(root.glob(pattern)):
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        assets[path.relative_to(root).as_posix()] = f"data:{mime};base64,{data}"
script = (
    "<script>window.libraryAssets="
    + json.dumps(assets)
    + """
const license = window.libraryAssets.LICENSE.split(',')[1]
window.libraryAssets.LICENSE = URL.createObjectURL(new Blob([atob(license)], {type:'text/plain'}))
</script>
"""
)
out = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "dist" / "Music-Library.html"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(html.replace("<script>", script + "<script>", 1), encoding="utf-8")
print(out)
