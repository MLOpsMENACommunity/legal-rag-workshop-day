"""Build or restore the Qdrant index from data/processed/articles.json.   (make index)

    python scripts/index.py            restore the snapshot if it matches articles.json, else build
    python scripts/index.py --force    always rebuild from articles.json (embeds every article)
    python scripts/index.py --snapshot after a build: save data/index/<collection>.snapshot + snapshot.json

Building embeds ~1,100 articles with two models plus the sparse BM25 vectors: about 13 minutes
on a 2-core CPU. Restoring a snapshot takes seconds. A snapshot is used only when its recorded
sha256 equals the current articles.json, so a changed corpus is always re-indexed.

The sha256 of the indexed articles.json is written to .index-state/articles.v2.sha256, the same
file the Workshop 4 indexer container reads, so it does not rebuild what is already there.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from dotenv import dotenv_values

ENV = {**dotenv_values(".env"), **os.environ}
QDRANT = f"http://localhost:{ENV.get('QDRANT_PORT') or 6333}"
COLLECTION = (ENV.get("COLLECTION_NAME") or "legel_document").strip()
ARTICLES = Path((ENV.get("ARTICLES_JSON") or "data/processed/articles.json").strip())
SNAPSHOT_DIR = Path("data/index")
SNAPSHOT = SNAPSHOT_DIR / f"{COLLECTION}.snapshot"
META = SNAPSHOT_DIR / "snapshot.json"
STATE = Path(".index-state/articles.v2.sha256")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def expected_points() -> int:
    """Same filter as IndexingStore.build_index: both texts at least 10 characters."""
    records = json.loads(ARTICLES.read_text(encoding="utf-8"))
    return sum(len((r.get("text_en") or "").strip()) >= 10 and len((r.get("ar_text") or "").strip()) >= 10
               for r in records)


def qdrant(method: str, path: str, data: bytes | None = None, headers: dict | None = None,
           timeout: float = 600):
    request = urllib.request.Request(f"{QDRANT}{path}", data=data, method=method, headers=headers or {})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def points() -> int | None:
    try:
        body = json.loads(qdrant("GET", f"/collections/{COLLECTION}", timeout=10))
    except urllib.error.HTTPError:
        return None
    return body["result"].get("points_count") or 0


def restore() -> None:
    boundary = uuid.uuid4().hex
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="snapshot"; '
            f'filename="{SNAPSHOT.name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()
    body = head + SNAPSHOT.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    qdrant("POST", f"/collections/{COLLECTION}/snapshots/upload?priority=snapshot&wait=true", body,
           {"Content-Type": f"multipart/form-data; boundary={boundary}"})


def save_snapshot(articles_hash: str) -> None:
    name = json.loads(qdrant("POST", f"/collections/{COLLECTION}/snapshots?wait=true"))["result"]["name"]
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    SNAPSHOT.write_bytes(qdrant("GET", f"/collections/{COLLECTION}/snapshots/{name}"))
    qdrant("DELETE", f"/collections/{COLLECTION}/snapshots/{name}")
    version = json.loads(qdrant("GET", "/", timeout=10)).get("version")
    META.write_text(json.dumps({"collection": COLLECTION, "articles_sha256": articles_hash,
                                "points": points(), "qdrant_version": version,
                                "size_bytes": SNAPSHOT.stat().st_size}, indent=2) + "\n")
    print(f"saved {SNAPSHOT} ({SNAPSHOT.stat().st_size / 1e6:.1f} MB) and {META}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--force", action="store_true", help="rebuild even if a snapshot or index matches")
    parser.add_argument("--snapshot", action="store_true", help="save a snapshot of the index afterwards")
    args = parser.parse_args()

    try:
        qdrant("GET", "/readyz", timeout=5)
    except OSError:
        print(f"Qdrant is not reachable on {QDRANT}: make up")
        return 1

    articles_hash, expected = sha256(ARTICLES), expected_points()
    current = STATE.read_text().strip() if STATE.exists() else ""
    start = time.perf_counter()

    if not args.force and current == articles_hash and points() == expected:
        print(f"index up to date: {expected} points for this articles.json")
    elif not args.force and SNAPSHOT.exists() and META.exists() \
            and json.loads(META.read_text()).get("articles_sha256") == articles_hash:
        print(f"restoring {SNAPSHOT} ({SNAPSHOT.stat().st_size / 1e6:.1f} MB)")
        restore()
    else:
        reason = "--force" if args.force else "no snapshot for this articles.json"
        print(f"building the index from {ARTICLES} ({reason}): about 13 minutes on a 2-core CPU")
        subprocess.run([sys.executable, "-m", "src.vectordb.build_index"], check=True)

    got = points()
    if got != expected:
        print(f"index has {got} points, expected {expected}: rerun with make index FORCE=1")
        return 1
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(articles_hash)
    print(f"index ready: {got} points in {time.perf_counter() - start:.0f}s")
    if args.snapshot:
        save_snapshot(articles_hash)
    return 0


if __name__ == "__main__":
    sys.exit(main())
