"""The two LLM providers send different request bodies to the same OpenAI client."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from src.llm.factory import get_llm
from src.llm.openai_compatible_client import OpenAICompatibleClient
from src.llm.vllm_client import VLLMClient
from src.schemas.llm import LLMRequest

VLLM_ONLY = {"extra_body", "presence_penalty", "top_k", "min_p", "repetition_penalty"}
STANDARD_OPENAI = {"model", "messages", "max_tokens", "temperature", "top_p", "stream"}


def make_config(provider: str) -> SimpleNamespace:
    return SimpleNamespace(
        LLM_PROVIDER=provider,
        LLM_MODEL_NAME="test-model",
        LLM_BASE_URL="http://llm.test/v1",
        LLM_API_KEY="test-key",
        LLM_TIMEOUT_SECONDS=5,
        LLM_MAX_NEW_TOKENS=128,
        LLM_TEMPERATURE=0.4,
        LLM_TOP_P=0.9,
        LLM_TOP_K=20,
        LLM_MIN_P=0.05,
        LLM_PRESENCE_PENALTY=1.5,
        LLM_REPETITION_PENALTY=1.1,
        LLM_ENABLE_THINKING=False,
        LLM_SYSTEM_PROMPT="Test system prompt",
    )


def generate_with_mock(provider: str):
    llm = get_llm(make_config(provider))
    response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="answer"))],
        usage=SimpleNamespace(prompt_tokens=3, completion_tokens=1, total_tokens=4),
    )
    create = AsyncMock(return_value=response)
    llm.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    result = asyncio.run(llm.generate(LLMRequest(query="question", context_documents=["doc"])))
    return llm, create.await_args.kwargs, result


def test_factory_picks_the_client_for_each_provider():
    assert type(get_llm(make_config("openai_compatible"))) is OpenAICompatibleClient
    assert type(get_llm(make_config("vllm"))) is VLLMClient


def test_factory_rejects_unknown_provider():
    with pytest.raises(ValueError, match="openai_compatible"):
        get_llm(make_config("sglang"))


def test_openai_compatible_sends_standard_parameters_only():
    _, body, result = generate_with_mock("openai_compatible")

    assert set(body) == STANDARD_OPENAI
    assert not VLLM_ONLY & set(body)
    assert body["model"] == "test-model"
    assert body["max_tokens"] == 128
    assert body["temperature"] == 0.4
    assert body["top_p"] == 0.9
    assert body["stream"] is False
    assert [m["role"] for m in body["messages"]] == ["system", "user"]
    assert result.provider == "openai_compatible"
    assert result.usage == {"prompt_tokens": 3, "completion_tokens": 1, "total_tokens": 4}


def test_vllm_keeps_its_vllm_sampling_options():
    _, body, result = generate_with_mock("vllm")

    assert body["presence_penalty"] == 1.5
    assert body["extra_body"] == {
        "top_k": 20,
        "min_p": 0.05,
        "repetition_penalty": 1.1,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    assert result.provider == "vllm"


def test_openai_compatible_stream_sends_standard_parameters_only():
    class FakeStream:
        def __aiter__(self):
            async def chunks():
                yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="hi"))])

            return chunks()

    llm = get_llm(make_config("openai_compatible"))
    create = AsyncMock(return_value=FakeStream())
    llm.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))

    async def collect():
        return [c async for c in llm.stream_generate(LLMRequest(query="question"))]

    assert asyncio.run(collect()) == ["hi"]
    body = create.await_args.kwargs
    assert set(body) == STANDARD_OPENAI
    assert body["stream"] is True
