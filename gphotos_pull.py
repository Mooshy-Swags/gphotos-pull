#!/usr/bin/env python3
"""Download every image from a link-shared Google Photos album into a
wallpaper directory, skipping files whose contents already exist there.

Usage: gphotos-pull <album-url> [--dest DIR] [--dry-run]

Unofficial: parses the public shared-album page, so it may break if Google
changes the page format.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
DATA_RE = re.compile(r"AF_initDataCallback\(\{key: 'ds:1'.*?data:(.*?), sideChannel", re.S)
EXT = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/heic": ".heic",
    "image/gif": ".gif",
}


def fetch(url):
    return urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60
    )


def album_items(page, final_url):
    """Return {base_url: (w, h)} for the whole album, following pagination."""
    d = json.loads(DATA_RE.search(page).group(1))
    items = {}

    def add(batch):
        for it in batch:
            url, w, h = it[1][0], it[1][1], it[1][2]
            items.setdefault(url, (w, h))

    add(d[1])
    tok, media_key = d[2], d[3][0]
    bl = re.search(r'"cfb2h":"([^"]*)"', page).group(1)
    sid = re.search(r'"FdrFJe":"([^"]*)"', page).group(1)
    auth = urllib.parse.parse_qs(urllib.parse.urlparse(final_url).query).get("key", [None])[0]
    rpc = "https://photos.google.com/_/PhotosUi/data/batchexecute?" + urllib.parse.urlencode(
        {"rpcids": "snAcKc", "source-path": "/share/x", "f.sid": sid, "bl": bl, "hl": "en", "rt": "c"}
    )
    while isinstance(tok, str) and tok:
        freq = json.dumps([[["snAcKc", json.dumps([media_key, tok, None, auth]), None, "generic"]]])
        req = urllib.request.Request(
            rpc,
            data=urllib.parse.urlencode({"f.req": freq}).encode(),
            headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"},
        )
        body = urllib.request.urlopen(req, timeout=60).read().decode()
        line = next(l for l in body.split("\n") if l.startswith('[["wrb.fr"'))
        inner = json.loads(json.loads(line)[0][2])
        add(inner[1])
        tok = inner[2]
    return items


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("url", help="shared album link (photos.app.goo.gl/... or photos.google.com/share/...)")
    ap.add_argument("--dest", default="~/Pictures/Wallpapers")
    ap.add_argument("--dry-run", action="store_true", help="list what would be downloaded; write nothing")
    args = ap.parse_args()

    dest = Path(args.dest).expanduser()
    resp = fetch(args.url)
    page = resp.read().decode("utf-8", "replace")
    items = album_items(page, resp.geturl())
    if not items:
        sys.exit("No media found. Is the album link-shared, and has Google changed the page format?")
    print(f"Found {len(items)} items in album.")
    if args.dry_run:
        for base, (w, h) in items.items():
            print(f"  {w}x{h}  {base[-16:]}")
        return

    dest.mkdir(parents=True, exist_ok=True)
    known = {sha256(p) for p in dest.rglob("*") if p.is_file()}
    new = dup = failed = skipped = existing = 0
    total = len(items)

    tmp = Path(tempfile.mkdtemp(prefix="gphotos-pull-"))
    try:
        for i, base in enumerate(items, 1):
            stem = f"gphotos_{hashlib.sha1(base.encode()).hexdigest()[:10]}"
            if any((dest / (stem + ext)).exists() for ext in EXT.values()):
                existing += 1
                print(f"[{i}/{total}] already have {stem}.*", flush=True)
                continue
            try:
                resp = fetch(base + "=d")
                ctype = resp.headers.get_content_type()
                if ctype not in EXT:
                    skipped += 1  # video or unsupported
                    print(f"[{i}/{total}] skipped (non-image: {ctype})", flush=True)
                    continue
                part = tmp / f"{i}.part"
                with open(part, "wb") as f:
                    shutil.copyfileobj(resp, f)
                digest = sha256(part)
                if digest in known:
                    dup += 1
                    print(f"[{i}/{total}] duplicate of existing file, skipped", flush=True)
                    continue
                name = stem + EXT[ctype]
                shutil.move(part, dest / name)
                known.add(digest)
                new += 1
                print(f"[{i}/{total}] saved {name}", flush=True)
            except Exception as e:
                failed += 1
                print(f"[{i}/{total}] failed: {e}", file=sys.stderr, flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"Done: {new} new, {existing} already present, {dup} duplicates skipped, "
          f"{skipped} non-image skipped, {failed} failed -> {dest}")


if __name__ == "__main__":
    main()
