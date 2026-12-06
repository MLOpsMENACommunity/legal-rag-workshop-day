import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from config.config import Config
from schemas.extracted_record import ExtractedRecord

VALID = {
    "article_number": 1,
    "ar_text": "نص",
    "text_en": "text",
    "is_repealed": False,
    "source_page": 1,
    "citation": "Egyptian Civil Code, Article 1",
}


def test_valid_record_passes():
    assert ExtractedRecord(**VALID).book is None


def test_extra_field_is_rejected():
    with pytest.raises(ValidationError):
        ExtractedRecord(**VALID, surprise="x")


def test_missing_required_field_is_rejected():
    bad = {k: v for k, v in VALID.items() if k != "ar_text"}
    with pytest.raises(ValidationError):
        ExtractedRecord(**bad)


def test_config_requires_env(monkeypatch):
    monkeypatch.delenv("COLLECTION_NAME")
    with pytest.raises(ValidationError):
        Config(_env_file=None)


@pytest.mark.skipif(not Path("data/processed/articles.json").exists(), reason="no data")
def test_committed_articles_json_matches_schema():
    for rec in json.loads(
        Path("data/processed/articles.json").read_text(encoding="utf-8")
    ):
        ExtractedRecord.model_validate(rec)


def test_llm_model_is_read_from_llm_model_or_its_old_name(monkeypatch):
    monkeypatch.delenv("LLM_MODEL_NAME", raising=False)
    monkeypatch.setenv("LLM_MODEL", "provider/model-a")
    assert Config(_env_file=None).LLM_MODEL_NAME == "provider/model-a"

    monkeypatch.delenv("LLM_MODEL")
    monkeypatch.setenv("LLM_MODEL_NAME", "provider/model-b")
    assert Config(_env_file=None).LLM_MODEL_NAME == "provider/model-b"


def test_llm_defaults_target_a_hosted_api_not_vllm(monkeypatch):
    for key in ("LLM_PROVIDER", "LLM_BASE_URL"):
        monkeypatch.delenv(key, raising=False)
    config = Config(_env_file=None)
    assert config.LLM_PROVIDER == "openai_compatible"
    assert config.LLM_BASE_URL != "http://vllm:8000/v1"


def test_config_ignores_keys_meant_for_other_tools(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("MLFLOW_TRACKING_URI=sqlite:///mlflow.db\nJUDGE_MODEL=judge\n", encoding="utf-8")
    assert Config(_env_file=env_file).COLLECTION_NAME
