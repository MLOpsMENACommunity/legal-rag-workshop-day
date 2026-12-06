"""Put the Egyptian Civil Code PDF in data/raw/ and check it is the right file.

    python scripts/pdf.py get --url URL [--soft]   download (if needed) and verify
    python scripts/pdf.py check --required 1|0      verify only (used by make check)

Standard library only, so it runs before any dependency is installed.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

TARGET = Path("data/raw/civil_code_1948.pdf")
EXPECTED_MD5 = "5086ef5f16f15d856278db943e58e948"  # from data/raw/civil_code_1948.pdf.dvc
EXPECTED_SIZE = 2_599_703
HANDBOOK = "https://drive.google.com/file/d/1NTXz0iNCPitlRezNLLqeDms8SVUZ8MGW/view"
WHERE = (
    "get it from the MLOps Practitioner handbook, Project 2 "
    f"({HANDBOOK}), save it as {TARGET}, or run: make pdf PDF_URL=<direct link>"
)


def md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def status(path: Path = TARGET) -> str | None:
    """None if the PDF is present and correct, else what is wrong."""
    if not path.exists():
        return f"{path} is missing"
    actual = md5(path)
    if actual != EXPECTED_MD5:
        return f"{path} has md5 {actual}, expected {EXPECTED_MD5} (wrong or partial file)"
    return None


def download(url: str) -> None:
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    print(f"downloading {url}")
    with tempfile.NamedTemporaryFile(dir=TARGET.parent, delete=False) as tmp:
        with urllib.request.urlopen(url, timeout=120) as response:
            shutil.copyfileobj(response, tmp)
        tmp_path = Path(tmp.name)
    problem = status(tmp_path)
    if problem:
        tmp_path.unlink(missing_ok=True)
        raise SystemExit(f"downloaded file rejected: {problem.replace(str(tmp_path), 'it')}")
    tmp_path.replace(TARGET)


def get(url: str, soft: bool) -> int:
    if status() is None:
        print(f"PDF OK: {TARGET} (md5 {EXPECTED_MD5})")
        return 0
    if url:
        download(url)
        print(f"PDF OK: {TARGET} (md5 {EXPECTED_MD5})")
        return 0
    print(f"PDF not downloaded: {status()}. To get it: {WHERE}")
    return 0 if soft else 1


def check(required: bool) -> int:
    problem = status()
    if problem is None:
        print(f"{TARGET} present, md5 OK")
        return 0
    if required:
        print(f"FIX: {problem}; {WHERE}")
        return 1
    print(f"WARN: {problem} (only Workshop 1 needs it; articles.json is committed)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("get")
    g.add_argument("--url", default="")
    g.add_argument("--soft", action="store_true", help="exit 0 when there is no URL")
    c = sub.add_parser("check")
    c.add_argument("--required", type=int, choices=[0, 1], default=1)
    args = parser.parse_args()
    if args.cmd == "get":
        return get(args.url.strip(), args.soft)
    return check(bool(args.required))


if __name__ == "__main__":
    sys.exit(main())
