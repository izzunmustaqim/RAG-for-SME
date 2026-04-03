"""Application configuration via Pydantic Settings.

All settings are read from environment variables or .env file.
This is the single source of truth for all configuration.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # -- LLM Configuration ---------------------------------------------------
    LLM_PROVIDER: str = Field(default="ollama", description="LLM provider: 'ollama' or 'openai'")
    OLLAMA_BASE_URL: str = Field(default="http://ollama:11434", description="Ollama server URL")
    OLLAMA_MODEL: str = Field(default="llama3.1", description="Ollama model name")
    EMBEDDING_MODEL: str = Field(default="nomic-embed-text", description="Embedding model name")
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key (only if LLM_PROVIDER=openai)")

    # -- ChromaDB ------------------------------------------------------------
    CHROMA_HOST: str = Field(default="chroma", description="ChromaDB server host")
    CHROMA_PORT: int = Field(default=8000, description="ChromaDB server port")

    # -- RAG Settings --------------------------------------------------------
    CHUNK_SIZE: int = Field(default=1000, description="Document chunk size in characters")
    CHUNK_OVERLAP: int = Field(default=200, description="Overlap between chunks in characters")
    TOP_K_RESULTS: int = Field(default=5, description="Number of similar chunks to retrieve")

    # -- Application ---------------------------------------------------------
    APP_HOST: str = Field(default="0.0.0.0", description="Application host")
    APP_PORT: int = Field(default=8000, description="Application port")
    LOG_LEVEL: str = Field(default="info", description="Logging level")
    MAX_UPLOAD_SIZE_MB: int = Field(default=50, description="Max upload file size in MB")
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./data/knowledge_base.db",
        description="SQLAlchemy database URL",
    )

    @property
    def is_privacy_mode(self) -> bool:
        """Check if running in privacy mode (all local, no cloud calls)."""
        return self.LLM_PROVIDER == "ollama"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
