"""Continuous training (CT) for a RAG system: re-index, evaluate, register.

Triggered by the CT workflow on a schedule, by hand, or by a drift / new-data event.
For RAG, "training" is rebuilding the knowledge index (and, later, fine-tuning embeddings).
Writes artifacts/manifest.json: corpus hash, article count, metrics and whether it is promotable.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

from .eval_gate import run
from .rag import DATA, load_index


def main(reason: str = "manual") -> int:
    out = Path("artifacts")
    out.mkdir(exist_ok=True)
    corpus = Path(DATA).read_bytes()
    load_index.cache_clear()
    docs, _ = load_index()
    metrics = run()
    promotable = metrics["faithfulness"] >= 0.75 and metrics["hit_at_5"] >= 0.80
    manifest = {
        "trigger": reason,
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "corpus_sha256": hashlib.sha256(corpus).hexdigest()[:16],
        "articles": len(docs),
        "metrics": {k: v for k, v in metrics.items() if k != "failures"},
        "promotable": promotable,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0 if promotable else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "manual"))
