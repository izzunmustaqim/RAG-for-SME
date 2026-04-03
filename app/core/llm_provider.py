"""LLM Provider Factory — The 'Privacy Mode' Switch.

When LLM_PROVIDER=ollama, all inference happens locally. Zero data leaves the network.
When LLM_PROVIDER=openai, uses OpenAI API (requires internet + API key).
"""

from langchain_core.language_models import BaseChatModel
from langchain_core.embeddings import Embeddings
from app.config import get_settings
from app.utils import logger


def get_llm() -> BaseChatModel:
    """Get the configured LLM instance.

    Returns:
        BaseChatModel: LangChain-compatible chat model (Ollama or OpenAI).
    """
    settings = get_settings()

    if settings.LLM_PROVIDER == "ollama":
        from langchain_ollama import ChatOllama

        logger.info(f"🔒 Privacy Mode: Using local Ollama model '{settings.OLLAMA_MODEL}'")
        return ChatOllama(
            model=settings.OLLAMA_MODEL,
            base_url=settings.OLLAMA_BASE_URL,
            temperature=0.3,
            num_ctx=4096,
        )

    elif settings.LLM_PROVIDER == "openai":
        from langchain_openai import ChatOpenAI

        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")

        logger.info("☁️ Cloud Mode: Using OpenAI API")
        return ChatOpenAI(
            model="gpt-4o-mini",
            api_key=settings.OPENAI_API_KEY,
            temperature=0.3,
        )

    else:
        raise ValueError(f"Unknown LLM provider: {settings.LLM_PROVIDER}. Use 'ollama' or 'openai'.")


def get_embeddings() -> Embeddings:
    """Get the configured embedding model.

    Returns:
        Embeddings: LangChain-compatible embedding model.
    """
    settings = get_settings()

    if settings.LLM_PROVIDER == "ollama":
        from langchain_ollama import OllamaEmbeddings

        logger.info(f"🔒 Privacy Mode: Using local embeddings '{settings.EMBEDDING_MODEL}'")
        return OllamaEmbeddings(
            model=settings.EMBEDDING_MODEL,
            base_url=settings.OLLAMA_BASE_URL,
        )

    elif settings.LLM_PROVIDER == "openai":
        from langchain_openai import OpenAIEmbeddings

        logger.info("☁️ Cloud Mode: Using OpenAI embeddings")
        return OpenAIEmbeddings(api_key=settings.OPENAI_API_KEY)

    else:
        raise ValueError(f"Unknown LLM provider: {settings.LLM_PROVIDER}")
