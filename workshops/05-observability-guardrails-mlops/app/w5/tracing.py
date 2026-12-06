"""Langfuse tracing that degrades gracefully.

If LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY are not set, every decorator is a no-op,
so the code, the tests and CI run with or without a Langfuse server.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

ENABLED = bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))

if ENABLED:
    from langfuse import get_client, observe  # noqa: F401
else:

    def observe(*_args: Any, **_kwargs: Any) -> Callable:  # type: ignore[no-redef]
        """No-op stand-in for langfuse.observe."""

        def wrap(fn: Callable) -> Callable:
            return fn

        if _args and callable(_args[0]) and not _kwargs:
            return _args[0]
        return wrap

    def get_client() -> None:  # type: ignore[no-redef]
        return None


def score_current_trace(name: str, value: float, comment: str | None = None) -> None:
    """Attach a score (e.g. faithfulness) to the active trace."""
    client = get_client()
    if client is None:
        return
    client.score_current_trace(name=name, value=value, comment=comment)


def tag_current_trace(**metadata: Any) -> None:
    client = get_client()
    if client is None:
        return
    client.update_current_trace(metadata=metadata)


def flush() -> None:
    client = get_client()
    if client is not None:
        client.flush()
