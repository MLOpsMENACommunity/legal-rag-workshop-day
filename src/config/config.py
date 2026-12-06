from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    
    APP_NAME:str = Field(min_length=3, max_length=100)
    ENGLISH_EMBEDDING:str
    ARABIC_EMBEDDING:str
    RERANKER_MODEL:str
    COLLECTION_NAME:str
    
    RETRIEVAL_LIMIT:int
    RETRIEVAL_RRF_LIMIT:int
    RETRIEVAL_RERANKED_LIMIT:int   
    
    RAW_PDF: str
    ARTICLES_JSON: str

    VALIDATE_SCHEMA: bool = True
    ENSURE_ASCII: bool = False
    INDENT: int = 2

    # openai_compatible: any hosted OpenAI-compatible API (the classroom default).
    # vllm: the local vLLM server from Workshop 4 (adds vLLM-only sampling options).
    LLM_PROVIDER: str = "openai_compatible"
    # The docs say LLM_MODEL; LLM_MODEL_NAME (the original name) still works.
    LLM_MODEL_NAME: str = Field(
        default="",
        validation_alias=AliasChoices("LLM_MODEL", "LLM_MODEL_NAME"),
    )
    # Empty means the OpenAI default endpoint; vLLM mode sets http://vllm:8000/v1.
    LLM_BASE_URL: str | None = None
    LLM_API_KEY: str = "EMPTY"
    LLM_TIMEOUT_SECONDS: int = 120
    LLM_MAX_NEW_TOKENS: int = 512
    LLM_TEMPERATURE: float = 1.0
    LLM_TOP_P: float = 1.0
    LLM_TOP_K: int = 20
    LLM_MIN_P: float = 0.0
    LLM_PRESENCE_PENALTY: float = 2.0

    LLM_REPETITION_PENALTY: float = 1.0
    HF_TOKEN: str | None = None
    LLM_ENABLE_THINKING: bool = False
    LLM_STREAMING_ENABLED: bool = True
    LLM_SYSTEM_PROMPT: str = (
        "You are a legal assistant. Answer using only the provided legal context. "
        "If the answer is unsupported, say so clearly. Use the same language "
        "as the user's query, Arabic or English."
    )
    LLM_MAX_CONTEXT_DOCS: int = 5
    LLM_MAX_CONTEXT_CHARS: int = 12000
    LLM_RETRY_COUNT: int = 2
    LLM_RETRY_BACKOFF_SECONDS: int = 2
    QDRANT_HOST: str = "qdrant"
    QDRANT_PORT: int = 6333
    # Cache Configuration
    CACHE_ENABLED: bool = True
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    CACHE_TTL_SECONDS: int = 3600
    SEMANTIC_CACHE_THRESHOLD: float = 0.12


    model_config = SettingsConfigDict(
        env_file=".env",
        # .env also holds settings for other tools (RAGAS judge, MLflow, vLLM, Langfuse):
        # ignore the keys this class does not define instead of refusing to start.
        extra="ignore",
    )
        
# if __name__ == '__main__':
#     setting = Config()
    
#     print(setting.APP_NAME)
#     print(setting.ARABIC_EMBEDDING)
#     print(setting.ENGLISH_EMBEDDING)
    
    
