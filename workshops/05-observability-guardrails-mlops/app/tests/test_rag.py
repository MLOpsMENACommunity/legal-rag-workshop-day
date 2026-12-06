from fastapi.testclient import TestClient

from w5.api import app
from w5.rag import ask


def test_ask_cites_the_right_article():
    out = ask("What is the limitation period for a damages claim from an unlawful act?")
    assert 172 in out["articles"]
    assert out["citation_valid"]
    assert "Article 172" in out["answer"]


def test_api_health_and_ask():
    c = TestClient(app)
    assert c.get("/health").json()["articles"] > 1000
    r = c.post("/ask", json={"question": "At what age does a person attain majority?"})
    assert r.status_code == 200 and 44 in r.json()["articles"]


def test_api_rate_limit_429():
    c = TestClient(app)
    codes = [c.post("/ask", json={"question": "sale contract price"}).status_code for _ in range(15)]
    assert 429 in codes
