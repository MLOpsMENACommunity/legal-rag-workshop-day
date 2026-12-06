"""POST /ask is an alias of POST /api/v1/rag/answer: same handler, same response."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from fastapi.testclient import TestClient

from main import app
from src.api.versions.v1 import rag
from src.schemas import LLMResponse

ARTICLE_44 = {
    "article_number": 44,
    "ar_text": "سن الرشد هي إحدى وعشرون سنة ميلادية كاملة",
    "text_en": "The age of majority is twenty-one full Gregorian years.",
    "book": None,
    "chapter": None,
    "section": None,
    "topic": "Legal capacity",
    "is_repealed": False,
    "source_page": 10,
    "citation": "Egyptian Civil Code, Article 44",
}


def test_ask_uses_the_same_handler_and_response_model():
    (ask,) = rag.ask_router.routes
    answer = next(r for r in rag.rag_router.routes if r.path == "/api/v1/rag/answer")
    assert ask.path == "/ask"
    assert ask.endpoint is answer.endpoint
    assert ask.response_model is answer.response_model is LLMResponse
    assert ask.methods == answer.methods == {"POST"}

    paths = app.openapi()["paths"]
    assert paths["/ask"]["post"]["responses"] == paths["/api/v1/rag/answer"]["post"]["responses"]


def fake_state():
    point = SimpleNamespace(payload=ARTICLE_44)
    llm = SimpleNamespace(
        generate=AsyncMock(
            return_value=LLMResponse(
                answer="The age of majority is 21 years (Article 44).",
                provider="openai_compatible",
                model="test-model",
            )
        )
    )
    reranker = MagicMock()
    reranker.rerank.side_effect = lambda query, payloads, lang, limit: payloads[:limit]
    return SimpleNamespace(
        qdrant_retrieval=SimpleNamespace(search=AsyncMock(return_value=[point])),
        reranker=reranker,
        llm=llm,
        semantic_cache=None,
    )


def test_both_paths_answer_with_a_citation():
    # No `with`: the lifespan (which loads the real models) does not run.
    client = TestClient(app)
    app.state.__dict__.update(fake_state().__dict__)

    for path in ("/ask", "/api/v1/rag/answer"):
        response = client.post(path, json={"question": "What is the legal age of majority?"})
        assert response.status_code == 200, response.text
        body = response.json()
        assert "Article 44" in body["answer"]
        assert body["provider"] == "openai_compatible"
