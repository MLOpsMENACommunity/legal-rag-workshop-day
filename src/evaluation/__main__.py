"""python -m src.evaluation run --limit 20 --run-name hybrid-k5   (or: make eval)

One command: ask -> score (retrieval, legal, RAGAS, bilingual) -> log to MLflow -> report.json
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from .bilingual import bilingual_agreement
from .client import HttpRagClient
from .gate import main as gate_main
from .golden_set import golden_set_fingerprint, load_golden_set
from .legal_checks import score_legal
from .retrieval_metrics import score_retrieval
from .runner import run_golden_set
from .tracking import log_run


class AllQuestionsFailed(RuntimeError):
    """Every request to the API failed: there is nothing to score."""


async def run(args: argparse.Namespace) -> dict[str, float]:
    items = load_golden_set(args.golden, limit=args.limit)
    # What the system under test was configured with (from .env): logged, not sent.
    system = {key.lower(): os.environ.get(key, "") for key in
              ("RETRIEVAL_LIMIT", "RETRIEVAL_RRF_LIMIT", "RETRIEVAL_RERANKED_LIMIT", "LLM_MODEL")}
    client = HttpRagClient(args.api)
    try:
        records = await run_golden_set(items, client)
    finally:
        await client.aclose()

    failed = [r for r in records if r.error is not None]
    if records and len(failed) == len(records):
        # Scoring and logging a run where nothing was answered would put a
        # meaningless row in MLflow and report success. Stop here instead.
        raise AllQuestionsFailed(
            f"all {len(records)} questions failed: is the API running on {args.api}? "
            f"make up, then see logs/api.log (first error: {str(failed[0].error)[:100]}; "
            f"nothing was scored or logged)")

    metrics: dict[str, float] = {"error_rate": sum(r.error is not None for r in records) / len(records)}
    metrics |= score_retrieval(records, k=args.k)        # free, deterministic
    metrics |= score_legal(records)                      # free, deterministic
    metrics |= bilingual_agreement(records, k=args.k)    # free, deterministic
    if not args.skip_ragas:                              # costs tokens
        from .ragas_eval import build_judge, build_metrics, judge_model, score_ragas
        args.judge = judge_model(args.judge)
        metrics |= await score_ragas(records, build_metrics(build_judge(args.judge)))

    params = {**system, "k": args.k, "n_questions": len(items), "chunking": args.chunking,
              "judge": args.judge or "none (free scorers only)",
              "golden_set_hash": golden_set_fingerprint(args.golden)}
    log_run(args.run_name, params, metrics, records, Path(args.out))
    for name, value in sorted(metrics.items()):
        print(f"{name:32s} {value:.3f}")
    return metrics


def cli() -> int:
    load_dotenv(".env")   # LLM_* / JUDGE_* / MLFLOW_TRACKING_URI for the judge and tracking
    p = argparse.ArgumentParser(prog="evaluation")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="evaluate the running API on the golden set")
    r.add_argument("--golden", default="evaluation/golden/golden_set.seed.jsonl",
                   help=".jsonl golden set, or evaluation/data/civil_code_rag_qa_benchmark.json")
    r.add_argument("--api", default=os.environ.get("API_URL", "http://localhost:4000"))
    r.add_argument("--limit", type=int, default=20)
    r.add_argument("--k", type=int, default=5)
    r.add_argument("--chunking", default="per-article", help="logged only: how the index was built")
    r.add_argument("--judge", default=None)
    r.add_argument("--skip-ragas", action="store_true", help="retrieval + legal checks only, zero tokens")
    r.add_argument("--run-name", default="baseline")
    r.add_argument("--out", default="reports/eval")

    g = sub.add_parser("gate", help="fail (exit 1) if the report is below the floors")
    g.add_argument("report")
    g.add_argument("--thresholds", default="evaluation/thresholds.toml")
    g.add_argument("--baseline", default=None)

    args = p.parse_args()
    if args.cmd == "run":
        try:
            asyncio.run(run(args))
        except AllQuestionsFailed as exc:
            print(f"FAILED: {exc}", file=sys.stderr)
            return 1
        return 0
    return gate_main(args.report, args.thresholds, args.baseline)


if __name__ == "__main__":
    sys.exit(cli())
