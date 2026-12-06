"""Rehearse the evaluator against the mock API, which has 5 planted mistakes.

    uv run --no-sync python scripts/eval_mock.py      (make eval-mock, also run in CI)

Passes when the free scorers catch the mistakes and the gate blocks: exit 1 with the
expected failures. Exits 1 itself if the gate lets the mock through.
"""

from __future__ import annotations

import subprocess
import sys
import time
import urllib.request

PORT = 8001
EXPECTED = ["hit@5", "citation_grounded"]   # caught by the free scorers (RAGAS metrics are skipped)

mock = subprocess.Popen([sys.executable, "-m", "src.evaluation.mock_api", "--port", str(PORT)])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/ask", data=b"{}", timeout=1)
        except urllib.error.HTTPError:
            break          # 404 for an unknown question: the server is up
        except OSError:
            time.sleep(0.2)
    run = [sys.executable, "-m", "src.evaluation", "run", "--api", f"http://127.0.0.1:{PORT}",
           "--skip-ragas", "--run-name", "mock", "--out", "reports/eval-mock"]
    subprocess.run(run, check=True)
    gate = subprocess.run([sys.executable, "-m", "src.evaluation", "gate", "reports/eval-mock/report.json"],
                          capture_output=True, text=True)
    print(gate.stdout)
finally:
    mock.terminate()

failed = [line.split()[1].rstrip(":") for line in gate.stdout.splitlines() if line.startswith("FAIL")]
missing = [m for m in EXPECTED if m not in failed]
if gate.returncode == 1 and not missing:
    print(f"OK: the gate blocked the mock ({len(failed)} failures, including {', '.join(EXPECTED)})")
    sys.exit(0)
print(f"UNEXPECTED: gate exit {gate.returncode}, did not catch {missing or '-'}")
sys.exit(1)
