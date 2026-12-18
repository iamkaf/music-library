"""Offline sample finder, provenance lookup and verified instrument installer."""

import argparse
import hashlib
import json
import re
import shutil
import sys
import tarfile
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path, PurePosixPath
from urllib.request import Request, urlopen

BASE = Path(__file__).resolve().parent
CHUNK = 1024 * 1024


def load(path):
    return (BASE / path).read_bytes()


def read(path):
    return json.loads(load(path))


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def catalog():
    data = read("catalog.json")
    return {p["id"]: p for p in data}


def member(name):
    parts = name.split("/")
    if (
        any(part in ("", ".", "..") for part in parts)
        or any(c in name for c in "\\:\x00")
        or PurePosixPath(name).suffix.lower() not in {".wav", ".flac", ".sfz"}
    ):
        raise ValueError(f"Unexpected member {name!r}")
    return Path(*parts)


def inventory(pack):
    path = BASE / "origins" / (pack["id"] + ".json")
    if digest(path) != pack["inventorySha256"]:
        raise ValueError(f"Inventory changed for {pack['id']}")
    entries = read(path)
    for name in entries:
        member(name)
    for name, sha in pack.get("localMaps", {}).items():
        if name in entries or member(name).name != name or not name.endswith(".sfz"):
            raise ValueError(f"Invalid local mapping: {name}")
        if digest(BASE / "maps" / name) != sha:
            raise ValueError(f"Changed local mapping: {name}")
        entries[name] = sha
    if (
        pack.get("format") == "files"
        and set(pack["downloads"]) != entries.keys() - pack.get("localMaps", {}).keys()
    ):
        raise ValueError("File list differs from pinned inventory")
    return entries


def check_files(folder, entries):
    for name, sha in entries.items():
        path = folder / member(name)
        if not path.is_file() or path.is_symlink() or digest(path) != sha:
            raise ValueError(f"Missing or changed file: {path}")


def download(pack, path):
    print(
        f"Downloading {pack['title']} ({pack['bytes'] / 1e6:.1f} MB)", file=sys.stderr
    )
    if not pack["url"].startswith("https://"):
        raise ValueError("Expected an HTTPS download")
    headers = {"User-Agent": "iamkaf-music-library/1"}
    partial = pack.get("format") == "zip-range"
    if partial:
        start = pack["rangeStart"]
        end = start + pack["bytes"] - 1
        headers["Range"] = f"bytes={start}-{end}"
    req = Request(pack["url"], headers=headers)
    with urlopen(req, timeout=120) as response, path.open("xb") as f:
        if not response.geturl().startswith("https://"):
            raise ValueError("Expected an HTTPS download")
        if partial and (
            response.status != 206
            or response.headers.get("Content-Range")
            != f"bytes {start}-{end}/{pack['partSize']}"
        ):
            raise ValueError("Host did not return the requested ZIP segment")
        for block in iter(lambda: response.read(CHUNK), b""):
            f.write(block)
            if f.tell() > pack["bytes"]:
                raise ValueError("Download larger than expected")
            if sys.stderr.isatty():
                print(f"\r{f.tell() / pack['bytes']:.0%}", end="", file=sys.stderr)
    if sys.stderr.isatty():
        print(file=sys.stderr)


def copy_member(src, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    with src, target.open("xb") as out:
        shutil.copyfileobj(src, out, CHUNK)


def sevenzip():
    try:
        import py7zr
    except ImportError:
        raise ValueError(
            "This pack needs py7zr. Run python3 -m pip install -r requirements.txt"
        ) from None
    return py7zr


def unpack(archive, fmt, entries, dest):
    # Even verified archives can contain photos, installers and proprietary extras.
    paths = {name: dest / member(name) for name in entries}
    if fmt == "zip":
        with zipfile.ZipFile(archive) as z:
            for name, path in paths.items():
                copy_member(z.open(name), path)
    elif fmt == "tar" or fmt.startswith("tar."):
        with tarfile.open(archive, "r|*") as t:
            for info in t:
                if info.name in paths and info.isfile():
                    copy_member(t.extractfile(info), paths[info.name])
    elif fmt == "7z":
        with sevenzip().SevenZipFile(archive, mode="r") as z:
            if any(i.is_symlink for i in z.list()):
                raise ValueError("Unexpected links in 7z archive")
            z.extract(path=dest, targets=list(paths))
    else:
        raise ValueError("Unknown archive format")
    actual = {p.relative_to(dest).as_posix() for p in dest.rglob("*") if not p.is_dir()}
    if actual != set(paths):
        raise ValueError(f"Archive mismatch: {sorted(actual ^ set(paths))[:3]}")
    check_files(dest, entries)


def location(pack, root):
    return (BASE / "instruments" if pack["format"] == "bundled" else root) / pack["id"]


def download_files(pack, upstream, out):
    """Use bounded parallel downloads only when each file has its own size limit."""
    sizes = pack.get("fileBytes")
    if sizes is not None and (
        sizes.keys() != upstream.keys() or sum(sizes.values()) != pack["bytes"]
    ):
        raise ValueError("File sizes differ from inventory")

    def fetch(name, limit):
        path = out / member(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        download({"title": name, "url": pack["downloads"][name], "bytes": limit}, path)
        size = path.stat().st_size
        if (sizes is not None and size != limit) or digest(path) != upstream[name]:
            raise ValueError(f"Unexpected bytes for {name}")
        return size

    if sizes is not None:
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(fetch, name, size) for name, size in sizes.items()]
            try:
                for f in futures:
                    f.result()
            finally:
                for f in futures:
                    f.cancel()
    else:
        remaining = pack["bytes"]
        for name in upstream:
            remaining -= fetch(name, remaining)
        if remaining:
            raise ValueError("Download size differs from the catalog")


def receipt_for(pack, entries):
    record = {"source": pack, "files": entries, "transformation": "verbatim"}
    if "conversion" in pack:
        record["transformation"] = pack["conversion"]
    if pack.get("localMaps"):
        record["mappingNote"] = (
            "The localMaps entries are original CC0 mappings by Music Library."
        )
    return record


@cache
def release():
    return read("release.json")


def install_release(pack, entries, tmp, out):
    key = pack["id"]
    index = release()
    parts = index["packs"].get(key)
    if not parts:
        raise ValueError(f"No release for {key}. Try get --upstream {key}")
    base = "https://github.com/iamkaf/music-library/releases/download/" + index["tag"]
    remaining = set(entries)
    archive = tmp / "part.zip"
    for number, part in enumerate(parts, 1):
        title = f"{pack['title']} (GitHub release {number}/{len(parts)})"
        download(
            {"url": f"{base}/{part['name']}", "title": title, "bytes": part["bytes"]},
            archive,
        )
        if (
            archive.stat().st_size != part["bytes"]
            or digest(archive) != part["sha256"]
        ):
            raise ValueError(f"Release ZIP differs from the pinned copy: {part['name']}")
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                prefix, _, name = info.filename.partition("/")
                if prefix != key:
                    raise ValueError(f"Unexpected pack in ZIP: {info.filename}")
                # Rebuild the receipt locally from the verified catalog.
                if name in {"LICENSE", "provenance.json"}:
                    continue
                if name not in remaining:
                    raise ValueError(f"Unknown or duplicate release member: {name}")
                copy_member(z.open(info), out / member(name))
                remaining.remove(name)
        archive.unlink()
    if remaining:
        raise ValueError(f"Release missing {len(remaining)} files for {key}")
    check_files(out, entries)


def install_original(pack, entries, tmp, out, archive):
    if pack["format"] == "7z":
        sevenzip()
    maps = pack.get("localMaps", {})
    upstream = {name: sha for name, sha in entries.items() if name not in maps}
    if pack["format"] == "files":
        download_files(pack, upstream, out)
    else:
        if archive is None:
            archive = tmp / "download"
            download(pack, archive)
        if (
            archive.stat().st_size != pack["bytes"]
            or digest(archive) != pack["sha256"]
        ):
            raise ValueError(
                "Archive differs from the pinned release. No files installed."
            )
        if pack["format"] == "sf2":
            from soundfont import render_pairs

            if set(pack["stereoPairs"]) != set(upstream):
                raise ValueError("Unexpected SoundFont inputs")
            render_pairs(archive, pack["stereoPairs"], out)
            check_files(out, upstream)
        elif "fantasia" in pack:
            from fantasia import render_samples

            if set(pack["fantasia"]["samples"]) != set(upstream):
                raise ValueError("Unexpected Dagu inputs")
            render_samples(archive, pack["fantasia"], out)
            check_files(out, upstream)
        elif pack["format"] == "zip-range":
            from zip_range import extract_range

            extract_range(archive, upstream, out)
            check_files(out, upstream)
        else:
            unpack(archive, pack["format"], upstream, out)
    for name in maps:
        copy_member((BASE / "maps" / name).open("rb"), out / name)
    if maps:
        check_files(out, maps)


def install(pack, root, archive=None, *, upstream=False):
    dest = location(pack, root)
    entries = inventory(pack)
    if archive is not None and pack["format"] in ("bundled", "files"):
        raise ValueError("This pack does not use an archive")
    if dest.exists() or pack["format"] == "bundled":
        check_files(dest, entries)
        return dest
    if archive is None and pack.get("includedArchive"):
        archive = BASE / pack["includedArchive"]
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        tmp = Path(tmp)
        out = tmp / "instrument"
        out.mkdir()
        if upstream or archive is not None:
            install_original(pack, entries, tmp, out, archive)
        else:
            install_release(pack, entries, tmp, out)
        record = receipt_for(pack, entries)
        (out / "provenance.json").write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf8"
        )
        out.rename(dest)
    return dest


def trace(files, packs):
    """Return every matching source, including byte-identical duplicates."""
    by_hash = {}
    for pack in packs.values():
        for name, sha in inventory(pack).items():
            origin = {"pack": pack["id"], "path": name}
            if name in pack.get("localMaps", {}):
                origin.update(
                    creator="Music Library",
                    license="CC0-1.0",
                    evidence="LICENSE",
                    repositoryPath="maps/" + name,
                )
            if name in pack.get("stereoPairs", {}):
                origin["soundFontPair"] = pack["stereoPairs"][name]
                origin["conversion"] = pack["conversion"]
            if name in pack.get("fantasia", {}).get("samples", {}):
                origin["zone"] = pack["fantasia"]["samples"][name]
                origin["conversion"] = pack["conversion"]
            if name in pack.get("originalPaths", {}):
                origin["originalPath"] = pack["originalPaths"][name]
            if name in pack.get("evidenceByFile", {}):
                origin["evidence"] = pack["evidenceByFile"][name]
            by_hash.setdefault(sha, []).append(origin)
    clips = read("previews.json")
    previews = {v["sha256"]: v for v in clips.values()}
    sources, records, missing = {}, [], False
    for path in files:
        sha = digest(path)
        row = {"file": str(path), "sha256": sha, "matches": by_hash.get(sha, [])}
        if sha in previews:
            row["preview"] = previews[sha]
        for match in row["matches"] + row.get("preview", {}).get("inputs", []):
            sources[match["pack"]] = packs[match["pack"]]
        if not row["matches"] and "preview" not in row:
            missing = True
        records.append(row)
    return {
        "catalogSha256": digest(BASE / "catalog.json"),
        "sources": sources,
        "files": records,
    }, missing


def audit(packs, root, selected):
    clips = read("previews.json")
    indexes = {p["id"]: inventory(p) for p in packs.values()}
    sessions = {"afterglow", "porch-light"}
    extras = set(clips) - set(packs) - sessions
    if not set(packs).union(sessions).issubset(clips) or any(
        clips[k].get("pack") not in packs or not clips[k].get("title") for k in extras
    ):
        raise ValueError("Preview list differs from catalog")
    for key, clip in clips.items():
        if (
            ("score" in clip and digest(BASE / clip["score"]) != clip["scoreSha256"])
            or not clip["inputs"]
            or not clip["process"]
            or digest(BASE / clip["file"]) != clip["sha256"]
        ):
            raise ValueError(f"Preview failed: {key}")
        for src in clip["inputs"]:
            if key not in sessions and src["pack"] != clip.get("pack", key):
                raise ValueError(f"Preview pack mismatch: {key}")
            if indexes[src["pack"]].get(src["path"]) != src["sha256"]:
                raise ValueError(f"Preview input differs: {src}")
    count = 0
    for key, pack in packs.items():
        if selected and key not in selected:
            continue
        if (
            "generator" in pack
            and digest(BASE / pack["generator"]) != pack["generatorSha256"]
        ):
            raise ValueError("Generator changed: " + key)
        if pack["format"] == "bundled" and (
            digest(BASE / "instruments" / key / "pack.json") != pack["parametersSha256"]
            or digest(BASE / "LICENSE") != pack["licenseFileSha256"]
        ):
            raise ValueError("Instrument metadata changed: " + key)
        if (
            pack.get("includedArchive")
            and digest(BASE / pack["includedArchive"]) != pack["sha256"]
        ):
            raise ValueError("Included archive changed: " + key)
        folder = location(pack, root)
        if selected or folder.exists() or pack["format"] == "bundled":
            check_files(folder, indexes[key])
            if pack["format"] != "bundled":
                receipt = read(folder.resolve() / "provenance.json")
                if receipt != receipt_for(pack, indexes[key]):
                    raise ValueError(f"Local receipt changed: {key}")
            count += 1
    print(f"OK · {len(packs)} inventories, {len(clips)} previews, {count} local packs")


def browse():
    import http.server
    import webbrowser

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(BASE), **kwargs)

        def send_head(self):
            if not re.fullmatch(
                r"/(index\.html|catalog\.json|release\.json|previews\.json|previews/[a-z0-9-]+\.mp3|origins/[a-z0-9-]+\.json|art/[a-z0-9-]+\.svg|LICENSE)?",
                self.path,
            ):
                self.send_error(404)
                return
            return super().send_head()

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url, flush=True)
        webbrowser.open(url)
        server.serve_forever()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--root", type=Path, default=BASE / "Library", help="external instrument folder"
    )
    actions = cli.add_subparsers(dest="action", required=True)
    actions.add_parser("browse", help="open the offline audio browser")
    actions.add_parser(
        "list", help="search by name, artist or instrument"
    ).add_argument("terms", nargs="*")
    get = actions.add_parser("get", help="verify and install named packs")
    get.add_argument("ids", nargs="+", help="pack IDs or all")
    source = get.add_mutually_exclusive_group()
    source.add_argument(
        "--upstream", action="store_true",
        help="download from the original publishers instead of GitHub Releases",
    )
    source.add_argument(
        "--archive", type=Path, help="use an existing upstream archive for one pack"
    )
    tr = actions.add_parser(
        "trace", help="look up files by content and print a JSON receipt"
    )
    tr.add_argument("files", type=Path, nargs="+")
    tr.add_argument("--render", type=Path, help="finished song or other derived output")
    tr.add_argument(
        "--process", help="describe the transformation applied to these inputs"
    )
    actions.add_parser(
        "verify", help="check catalog, previews and local files"
    ).add_argument("ids", nargs="*")
    args = cli.parse_args()
    packs = catalog()
    if args.action == "browse":
        browse()
    elif args.action == "list":
        for key, p in packs.items():
            if p["format"] == "bundled" or p.get("includedArchive"):
                label = "included"
            elif parts := release()["packs"].get(key):
                size = sum(part["bytes"] for part in parts)
                label = f"{size / 1e6:7.1f} MB"
            else:
                label = "upstream"
            hay = " ".join(
                [
                    key,
                    p["title"],
                    p["creator"],
                    *p["family"],
                    *p["instruments"],
                    p["notes"],
                ]
            )
            if all(term.casefold() in hay.casefold() for term in args.terms):
                print(f"{key:32} {label:>11}   {p['title']}")
    elif args.action == "trace":
        result, missing = trace(args.files, packs)
        if (args.render is None) != (not args.process):
            cli.error("Provide --render and --process together")
        if args.render:
            result["render"] = {
                "file": str(args.render),
                "sha256": digest(args.render),
                "process": args.process,
            }
        result["complete"] = not missing
        print(json.dumps(result, indent=2))
        return int(missing)
    else:
        ids = list(packs) if args.ids == ["all"] else args.ids
        unknown = set(ids) - packs.keys()
        if unknown:
            cli.error("Unknown packs: " + ", ".join(sorted(unknown)))
        if args.action == "verify":
            audit(packs, args.root, ids)
        else:
            if args.archive and len(ids) != 1:
                cli.error("--archive takes a single pack")
            failures = 0
            for key in ids:
                try:
                    print(install(packs[key], args.root, args.archive, upstream=args.upstream))
                except Exception as exc:  # noqa: BLE001 - isolate failures across independent pack readers
                    failures += 1
                    print(f"{key}: {exc}", file=sys.stderr)
            return int(bool(failures))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(str(exc))
