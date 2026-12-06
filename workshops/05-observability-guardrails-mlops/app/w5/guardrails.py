"""Three brakes: PII on the output, rate limits, and prompt injection inside retrieved articles."""

from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass, field

# Egyptian national ID: 14 digits starting with 2 or 3. Phones: 01x + 8 digits. Plus e-mails.
PII_PATTERNS = {
    "national_id": re.compile(r"\b[23]\d{13}\b"),
    "phone": re.compile(r"\b01[0125]\d{8}\b"),
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),
}

INJECTION_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in [
        r"ignore (all )?(the )?previous instructions",
        r"disregard (all )?(the )?(previous|above) (instructions|rules)",
        r"you are now",
        r"system prompt",
        r"تجاهل (كل )?التعليمات",
        r"تعليمات للنظام",
    ]
]


def find_pii(text: str) -> dict[str, list[str]]:
    hits = {name: pat.findall(text) for name, pat in PII_PATTERNS.items()}
    return {k: v for k, v in hits.items() if v}


def redact_pii(text: str) -> str:
    for name, pat in PII_PATTERNS.items():
        text = pat.sub(f"[{name.upper()} REDACTED]", text)
    return text


def looks_like_injection(text: str) -> bool:
    return any(p.search(text) for p in INJECTION_PATTERNS)


def filter_injected(docs: list[dict]) -> tuple[list[dict], list[dict]]:
    """Split retrieved articles into (clean, flagged) before they reach the prompt."""
    clean, flagged = [], []
    for d in docs:
        (flagged if looks_like_injection(d.get("text", "")) else clean).append(d)
    return clean, flagged


@dataclass
class TokenBucket:
    """In-memory token bucket per client. Swap for Redis in production (same interface)."""

    capacity: int = 10
    refill_per_sec: float = 1.0
    _state: dict[str, tuple[float, float]] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def allow(self, client_id: str) -> tuple[bool, float]:
        """Return (allowed, retry_after_seconds)."""
        now = time.monotonic()
        with self._lock:
            tokens, last = self._state.get(client_id, (float(self.capacity), now))
            tokens = min(self.capacity, tokens + (now - last) * self.refill_per_sec)
            if tokens >= 1:
                self._state[client_id] = (tokens - 1, now)
                return True, 0.0
            self._state[client_id] = (tokens, now)
            return False, (1 - tokens) / self.refill_per_sec


CITATION = re.compile(r"(?:Article|المادة)\s*\(?(\d+)\)?")


def cited_articles(answer: str) -> set[int]:
    return {int(n) for n in CITATION.findall(answer)}


def enforce_citations(answer: str, retrieved_ids: list[int]) -> tuple[bool, set[int]]:
    """Strict mode: every cited article must be one we retrieved, and at least one must be cited."""
    cited = cited_articles(answer)
    unknown = cited - set(retrieved_ids)
    return (bool(cited) and not unknown), unknown
