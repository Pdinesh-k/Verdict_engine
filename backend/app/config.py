from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    gemini_api_key: str
    tavily_api_key: str = ""
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333

    model_intent: str = "gemini-2.0-flash-lite"  # fastest — just extracts JSON form fields
    model_fast: str = "gemini-2.5-flash"          # debate + coder
    model_smart: str = "gemini-2.5-flash"          # judge

    max_debate_rounds: int = 1  # 1 round = 3× faster; increase for depth
    code_execution_timeout: int = 30
    sandbox_dir: str = "/tmp/sandbox"

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
