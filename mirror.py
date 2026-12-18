"""Build a resumable GitHub release from the pinned Music Library inventories."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import zipfile

import library

REPO = "iamkaf/music-library"
API = f"repos/{REPO}/releases"
FINGERPRINT = library.digest(library.BASE / "catalog.json")
TAG = "samples-" + FINGERPRINT[:12]
TITLE = "Music Library · CC0 samples"
PART_LIMIT = 1800 * 1024**2
SHARDS = 6


def write_member(z, name, data):
    # Fixed timestamps and permissions make retries byte-identical.
    z.writestr(zipfile.ZipInfo(name), data)


def package(pack, work, limit=PART_LIMIT):
    """Return independent ZIPs that merge into one instrument directory."""
    key = pack["id"]
    if pack["license"] != "CC0-1.0" or not re.fullmatch("[a-z0-9-]+", key):
        raise ValueError(f"Unexpected pack {key}")
    entries = library.inventory(pack)
    folder = library.install(pack, work, upstream=True)
    groups = [[]]
    size = 0
    for name in sorted(entries):
        path = folder / library.member(name)
        length = path.stat().st_size
        if length > limit:
            raise ValueError(f"Single file too large: {name}")
        if size + length > limit:
            groups.append([])
            size = 0
        groups[-1].append(name)
        size += length
    for number, group in enumerate(groups, 1):
        tmp = work / "part.zip"
        with zipfile.ZipFile(tmp, "w") as z:
            if number == 1:
                receipt = library.receipt_for(pack, entries)
                write_member(z, key + "/provenance.json", json.dumps(receipt, indent=2) + "\n")
                write_member(z, key + "/LICENSE", library.load("LICENSE"))
            for name in group:
                path = folder / library.member(name)
                info = zipfile.ZipInfo(key + "/" + name)
                with path.open("rb") as src, z.open(info, "w") as out:
                    shutil.copyfileobj(src, out, library.CHUNK)
        if tmp.stat().st_size >= 2**31:
            raise ValueError("ZIP exceeds GitHub's asset limit")
        sha = library.digest(tmp)
        part = f"{number:02}-of-{len(groups):02}"
        yield tmp.rename(work / f"{key}--{part}--{sha[:16]}.zip"), sha


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)


def api(endpoint, *args):
    return json.loads(gh("api", endpoint, *args))


def draft(create=False):
    if api(f"repos/{REPO}")["visibility"] != "public":
        raise RuntimeError("Public repositories only")
    releases = api(API + "?per_page=100", "--paginate", "--slurp")
    for page in releases:
        for item in page:
            if item["tag_name"] == TAG:
                if not item["draft"] or FINGERPRINT not in item["body"]:
                    raise RuntimeError(f"Refusing to modify existing release {TAG}")
                return item["id"]
    if not create:
        raise RuntimeError("No matching draft")
    return api(API, "-f", f"tag_name={TAG}", "-f", f"name={TITLE}",
               "-f", "target_commitish=" + os.environ["GITHUB_SHA"],
               "-F", "draft=true", "-f", f"body=Catalog SHA-256 {FINGERPRINT}")["id"]


def assets(rid):
    pages = api(f"{API}/{rid}/assets?per_page=100", "--paginate", "--slurp")
    return {a["name"]: a for page in pages for a in page}


def complete(key, remote):
    parts = set()
    total = None
    for name, asset in remote.items():
        if not name.startswith(key + "--"):
            continue
        match = re.fullmatch(r"(.+)--(\d+)-of-(\d+)--([a-f0-9]{16})\.zip", name)
        if not match or asset["state"] != "uploaded":
            return False
        _, index, count, prefix = match.groups()
        sha = asset.get("digest") or ""
        if not re.fullmatch("sha256:[a-f0-9]{64}", sha) or not sha[7:].startswith(prefix):
            return False
        if total not in (None, int(count)) or int(index) in parts:
            return False
        total = int(count)
        parts.add(int(index))
    return bool(total) and parts == set(range(1, total + 1))


def upload(rid, path, sha):
    # Check the server digest even if the connection dropped during upload.
    for attempt in range(3):
        current = assets(rid).get(path.name)
        if current and current["state"] == "uploaded":
            if current.get("digest") != "sha256:" + sha:
                raise ValueError(f"Upload digest mismatch for {path.name}")
            return
        if attempt == 2:
            break
        args = ["gh", "release", "upload", TAG, str(path), "--repo", REPO]
        if current and current["state"] == "starter":
            args.append("--clobber")
        subprocess.run(args, check=False)
        if attempt:
            time.sleep(5)
    raise RuntimeError(f"Upload failed for {path.name}")


def assign(packs):
    # Balance source bytes while keeping the two largest packs on separate disks.
    bins = [[] for _ in range(SHARDS)]
    sizes = [0] * SHARDS
    for p in sorted(packs.values(), key=lambda p: -p["bytes"]):
        i = sizes.index(min(sizes))
        bins[i].append(p)
        sizes[i] += p["bytes"]
    return bins


def build(rid, packs, shard):
    remote = assets(rid)
    failures = []
    for p in assign(packs)[shard]:
        key = p["id"]
        if complete(key, remote):
            print("Already uploaded", key)
            continue
        for attempt in range(2):
            try:
                print("Building", key, flush=True)
                with tempfile.TemporaryDirectory() as tmp:
                    for path, sha in package(p, Path(tmp)):
                        upload(rid, path, sha)
                        path.unlink()
                print("Verified", key, flush=True)
                break
            except Exception as exc:
                print(f"{key} failed: {exc}", flush=True)
                if attempt:
                    failures.append(key)
                else:
                    time.sleep(5)
    if failures:
        raise RuntimeError("Incomplete packs: " + ", ".join(failures))


def release_index(remote, packs):
    """Pin the published asset sizes and digests for offline lookup."""
    index = {}
    for key in sorted(packs):
        if not complete(key, remote):
            raise ValueError(f"Incomplete release for {key}")
        index[key] = [
            {"name": name, "bytes": asset["size"], "sha256": asset["digest"][7:]}
            for name, asset in sorted(remote.items()) if name.startswith(key + "--")
        ]
    return {"tag": TAG, "packs": index}


def publish(rid, packs):
    remote = assets(rid)
    missing = [key for key in packs if not complete(key, remote)]
    if missing or any(n != "SHA256SUMS" and n.split("--")[0] not in packs for n in remote):
        raise RuntimeError(f"Unexpected assets or incomplete packs: {missing}")
    sums = "".join(f"{a['digest'][7:]}  {n}\n" for n, a in sorted(remote.items())
                   if n != "SHA256SUMS")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "SHA256SUMS"
        path.write_text(sums, encoding="utf8")
        upload(rid, path, library.digest(path))
    audio = sum(p["wavCount"] + p["flacCount"] for p in packs.values())
    sfz = sum(p["sfzCount"] for p in packs.values())
    notes = f"""**{len(packs)} packs · {audio:,} samples · {sfz:,} SFZ files · CC0 1.0**

Find the pack ID in the [catalog](https://github.com/{REPO}/blob/{TAG}/CATALOG.md).
Download every ZIP starting with that ID and two hyphens. Extract all parts into
the same directory. Keep the resulting folder structure intact for SFZ playback.
Each instrument includes a license and a provenance.json with per-file hashes.

To download everything with GitHub CLI, run the following in an empty folder.

```sh
gh release download {TAG} --repo {REPO}
sha256sum -c SHA256SUMS
for file in *.zip; do unzip -q "$file" || exit 1; done
```

Catalog SHA-256 `{FINGERPRINT}`"""
    result = api(f"{API}/{rid}", "-X", "PATCH", "-F", "draft=false", "-f", "body=" + notes)
    print(result["html_url"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "build", "publish", "index"])
    parser.add_argument("--shard", type=int, choices=range(SHARDS), default=0)
    args = parser.parse_args()
    if args.action == "index":
        published = api(f"{API}/tags/{TAG}")
        index = release_index(assets(published["id"]), library.catalog())
        (library.BASE / "release.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf8")
        parser.exit()
    release = draft(create=args.action == "prepare")
    print(f"{TAG} / release {release}", flush=True)
    if args.action == "build":
        build(release, library.catalog(), args.shard)
    elif args.action == "publish":
        publish(release, library.catalog())
