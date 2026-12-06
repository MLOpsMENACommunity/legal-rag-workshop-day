"""Quality gate for CI and CT.

Runs the golden set through the real pipeline and measures:
  hit@5            : the expected article is among the 5 articles given to the generator
  citation_valid   : the answer cites only retrieved articles (no made-up citations)
  faithful         : the answer cites an expected article (offline proxy for faithfulness)

Exit code 1 when any metric is under its threshold, so the pull request cannot merge.
With LLM_API_KEY set the generator is a real LLM; run RAGAS from W3 for the full picture.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .guardrails import cited_articles
from .rag import ask
from .tracing import flush

GOLDEN = Path(__file__).resolve().parent.parent / "data" / "golden.jsonl"


def run(golden: Path = GOLDEN) -> dict:
    rows = [json.loads(line) for line in golden.read_text(encoding="utf-8").splitlines() if line.strip()]
    hits = valid = faithful = 0
    failures = []
    for r in rows:
        out = ask(r["q"])
        exp = set(r["expected"])
        hit = bool(exp & set(out["articles"]))
        cit = cited_articles(out["answer"])
        faith = bool(exp & cit)
        hits += hit
        valid += out["citation_valid"]
        faithful += faith
        if not (hit and faith):
            failures.append(
                {"q": r["q"], "expected": r["expected"], "got": out["articles"], "cited": sorted(cit)}
            )
    n = len(rows)
    flush()
    return {
        "n": n,
        "hit_at_5": round(hits / n, 3),
        "citation_valid": round(valid / n, 3),
        "faithfulness": round(faithful / n, 3),
        "failures": failures,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-faithfulness", type=float, default=0.75)
    ap.add_argument("--min-hit", type=float, default=0.80)
    ap.add_argument("--out", default="eval_report.json")
    a = ap.parse_args()
    rep = run()
    Path(a.out).write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "failures"}, indent=2))
    ok = rep["faithfulness"] >= a.min_faithfulness and rep["hit_at_5"] >= a.min_hit
    if not ok:
        print(
            f"GATE FAILED: faithfulness {rep['faithfulness']} (min {a.min_faithfulness}), "
            f"hit@5 {rep['hit_at_5']} (min {a.min_hit})"
        )
        for f in rep["failures"]:
            print("  -", f)
        return 1
    print("GATE PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
