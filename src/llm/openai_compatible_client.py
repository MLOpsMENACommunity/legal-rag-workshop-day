"""Client for any hosted OpenAI-compatible chat API (the classroom default).

Same prompt, streaming and health check as VLLMClient. The only difference is the
request body: it sends standard OpenAI chat parameters only. The vLLM sampling
options (`top_k`, `min_p`, `repetition_penalty`, `chat_template_kwargs`) and the
vLLM-tuned `presence_penalty` are left out, because strict hosted APIs reject
fields they do not know.
"""

from src.llm.vllm_client import VLLMClient
from src.schemas import LLMRequest


class OpenAICompatibleClient(VLLMClient):
    provider = "openai_compatible"

    def generation_options(self, request: LLMRequest) -> dict:
        config = self.config
        return {
            "max_tokens": (
                request.max_tokens
                if request.max_tokens is not None
                else config.LLM_MAX_NEW_TOKENS
            ),
            "temperature": (
                request.temperature
                if request.temperature is not None
                else config.LLM_TEMPERATURE
            ),
            "top_p": request.top_p if request.top_p is not None else config.LLM_TOP_P,
        }
