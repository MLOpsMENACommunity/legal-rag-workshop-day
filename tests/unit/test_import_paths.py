"""The API must import with only the repo root on sys.path, as in the Docker image.

pytest adds `src` to sys.path (pythonpath in pyproject.toml) and `uv sync` installs the
project, so an import such as `from llm.base import ...` works in tests and in a local
venv but crashes the container, which runs `uv sync --no-install-project`.
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

STRIP_SRC = (
    "import sys, os; "
    "src = os.path.join(os.getcwd(), 'src'); "
    "sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != src]; "
)


def import_without_src(module: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONPATH": ""}
    return subprocess.run(
        [sys.executable, "-c", STRIP_SRC + f"import {module}"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )


def test_llm_factory_imports_without_src_on_path():
    result = import_without_src("src.llm.factory")
    assert result.returncode == 0, result.stderr[-2000:]


def test_main_imports_without_src_on_path():
    result = import_without_src("main")
    assert result.returncode == 0, result.stderr[-2000:]
