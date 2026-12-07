"""Workshop 3 checks, run by `make check`. Each prints one line; failures end with FIX:."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def evalfree() -> int:
    out = Path("reports/eval-check")
    cmd = [sys.executable, "-m", "src.evaluation", "run", "--skip-ragas", "--limit", "5",
           "--run-name", "make-check", "--out", str(out)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        last = (result.stderr.strip().splitlines() or ["?"])[-1]
        if "questions failed" in last:   # the evaluator could not reach the API at all
            print("FIX: 100% of the 5 questions failed: make up, then see logs/api.log")
        else:
            print(f"FIX: make eval-free failed: {last[:120]}")
        return 1
    metrics = json.loads((out / "report.json").read_text())["metrics"]
    if metrics.get("error_rate", 1) > 0:
        print(f"FIX: {metrics['error_rate']:.0%} of the 5 questions failed: make up, then see logs/api.log")
        return 1
    print(f"eval-free on 5 questions: hit@5 {metrics.get('hit@5', 0):.2f}, "
          f"citation_present {metrics.get('citation_present', 0):.2f}, report in {out}")
    return 0


def mlflow_run() -> int:
    import mlflow

    uri = os.environ.get("MLFLOW_TRACKING_URI") or "sqlite:///mlflow.db"
    mlflow.set_tracking_uri(uri)
    try:
        mlflow.set_experiment("make-check")
        with mlflow.start_run(run_name="make-check") as run:
            mlflow.log_param("check", "make check")
            mlflow.log_metric("ok", 1.0)
            with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
                f.write("make check artifact")
            mlflow.log_artifact(f.name)
        os.unlink(f.name)
    except Exception as exc:
        print(f"FIX: MLflow could not write a run to {uri} ({type(exc).__name__}: {exc})"[:200])
        return 1
    print(f"MLflow wrote run {run.info.run_id[:8]} to {uri}")
    return 0


if __name__ == "__main__":
    os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
    sys.exit({"evalfree": evalfree, "mlflow": mlflow_run}[sys.argv[1]]())
