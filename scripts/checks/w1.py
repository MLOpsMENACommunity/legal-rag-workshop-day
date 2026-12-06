"""Workshop 1 checks, run by `make check`. Each prints one line; failures end with FIX:."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from pydantic import ValidationError  # noqa: E402

from src.schemas.extracted_record import ExtractedRecord  # noqa: E402

ARTICLES = Path(os.environ.get("ARTICLES_JSON", "data/processed/articles.json"))


def articles() -> int:
    if not ARTICLES.exists():
        print(f"FIX: {ARTICLES} is missing: make extract (needs the PDF)")
        return 1
    records = json.loads(ARTICLES.read_text(encoding="utf-8"))
    errors = []
    for i, record in enumerate(records):
        try:
            ExtractedRecord.model_validate(record)
        except ValidationError as exc:
            errors.append(f"record {i}: {exc.errors()[0]['msg']}")
    numbers = [r.get("article_number") for r in records]
    duplicates = len(numbers) - len(set(numbers))
    if errors or duplicates:
        print(f"FIX: {len(errors)} invalid records, {duplicates} duplicate article numbers "
              f"(first: {errors[0] if errors else '-'}); rerun make extract")
        return 1
    print(f"{len(records)} records valid against ExtractedRecord, no duplicates")
    return 0


if __name__ == "__main__":
    sys.exit({"articles": articles}[sys.argv[1]]())
