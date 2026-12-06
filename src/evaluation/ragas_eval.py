"""The four RAGAS metrics, scored by an LLM judge. Every call costs tokens: use 20 questions in the room."""
from __future__ import annotations

import asyncio
import os
from statistics import mean

from openai import AsyncOpenAI
from ragas.embeddings import HuggingFaceEmbeddings
from ragas.llms import llm_factory
from ragas.metrics.collections import (
    AnswerRelevancy,
    ContextPrecisionWithReference,
    ContextRecall,
    Faithfulness,
)

from .golden_set import QuestionType
from .runner import Record


def judge_setting(name: str) -> str | None:
    """JUDGE_<name>, falling back to the generator's LLM_<name> (LLM_MODEL_NAME is the old name)."""
    for key in (f"JUDGE_{name}", f"LLM_{name}", *(["LLM_MODEL_NAME"] if name == "MODEL" else [])):
        if os.environ.get(key, "").strip():
            return os.environ[key].strip()
    return None


def judge_model(model: str | None = None) -> str:
    return model or judge_setting("MODEL") or ""


def build_judge(model: str | None = None):
    """The judge is a separate model choice from the generator. Log it: a new judge = new scores."""
    client = AsyncOpenAI(base_url=judge_setting("BASE_URL"), api_key=judge_setting("API_KEY") or "EMPTY")
    return llm_factory(judge_model(model), client=client)


def build_metrics(judge, embedding_model: str | None = None) -> dict:
    # Multilingual embeddings for answer relevancy: Arabic matters. Defaults to the
    # embedding model the system already downloaded (ENGLISH_EMBEDDING, Qwen3-Embedding).
    embedding_model = embedding_model or os.environ.get("JUDGE_EMBEDDING") or os.environ.get(
        "ENGLISH_EMBEDDING", "Qwen/Qwen3-Embedding-0.6B")
    embeddings = HuggingFaceEmbeddings(model=embedding_model)
    return {
        "faithfulness": Faithfulness(llm=judge),
        "answer_relevancy": AnswerRelevancy(llm=judge, embeddings=embeddings),
        "context_precision": ContextPrecisionWithReference(llm=judge),
        "context_recall": ContextRecall(llm=judge),
    }


async def _score_one(r: Record, metrics: dict) -> None:
    contexts = [c.text for c in r.contexts]
    inputs = {
        "faithfulness": dict(user_input=r.item.question, response=r.answer, retrieved_contexts=contexts),
        "answer_relevancy": dict(user_input=r.item.question, response=r.answer),
        "context_precision": dict(user_input=r.item.question, reference=r.item.reference_answer,
                                  retrieved_contexts=contexts),
        "context_recall": dict(user_input=r.item.question, reference=r.item.reference_answer,
                               retrieved_contexts=contexts),
    }
    for name, metric in metrics.items():
        try:
            r.scores[name] = float((await metric.ascore(**inputs[name])).value)
        except Exception:                 # a judge failure is "unknown", not 0
            r.scores[name] = None


async def score_ragas(records: list[Record], metrics: dict, concurrency: int = 4) -> dict[str, float]:
    # Out-of-scope questions have no supporting context, so these metrics do not apply to them.
    todo = [r for r in records if r.error is None and r.item.type != QuestionType.OUT_OF_SCOPE]
    gate = asyncio.Semaphore(concurrency)

    async def guarded(r: Record) -> None:
        async with gate:
            await _score_one(r, metrics)

    await asyncio.gather(*(guarded(r) for r in todo))
    return {name: mean(vals) for name in metrics
            if (vals := [r.scores[name] for r in todo if r.scores.get(name) is not None])}
