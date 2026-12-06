from src.config import Config
from src.llm.base import BaseLLM
from src.llm.openai_compatible_client import OpenAICompatibleClient
from src.llm.vllm_client import VLLMClient
from src.logger import Logger

logger = Logger().logger

PROVIDERS = {
    # any hosted OpenAI-compatible API: standard chat parameters only
    "openai_compatible": OpenAICompatibleClient,
    # the local vLLM server (Workshop 4): adds vLLM-only sampling options
    "vllm": VLLMClient,
}


def get_llm(config: Config) -> BaseLLM:
    client_class = PROVIDERS.get(config.LLM_PROVIDER)
    if client_class is None:
        logger.error(f"Unsupported LLM provider: {config.LLM_PROVIDER}")
        raise ValueError(
            f"Unsupported LLM provider {config.LLM_PROVIDER!r}; "
            f"use one of {sorted(PROVIDERS)}"
        )
    logger.info(f"Initializing {client_class.__name__} for {config.LLM_PROVIDER}")
    return client_class(config)
