"""Health Check API — Reports system status for all services."""

from fastapi import APIRouter
import httpx

from app.config import get_settings
from app.core.vector_store import check_health as check_chroma_health
from app.models.schemas import HealthResponse, ServiceStatus

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Check the health of all system services.

    Returns status of: API, ChromaDB, and Ollama/LLM provider.
    """
    settings = get_settings()
    services = {}
    overall_healthy = True

    # API is healthy if we're responding
    services["api"] = ServiceStatus(status="healthy", message="FastAPI is running")

    # Check ChromaDB
    try:
        if check_chroma_health():
            services["chromadb"] = ServiceStatus(status="healthy", message="ChromaDB is reachable")
        else:
            services["chromadb"] = ServiceStatus(status="unhealthy", message="ChromaDB is not responding")
            overall_healthy = False
    except Exception as e:
        services["chromadb"] = ServiceStatus(status="unhealthy", message=str(e))
        overall_healthy = False

    # Check LLM Provider
    if settings.LLM_PROVIDER == "ollama":
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
                if resp.status_code == 200:
                    models = resp.json().get("models", [])
                    model_names = [m.get("name", "") for m in models]
                    if any(settings.OLLAMA_MODEL in name for name in model_names):
                        services["llm"] = ServiceStatus(
                            status="healthy",
                            message=f"Ollama is running with model '{settings.OLLAMA_MODEL}'",
                        )
                    else:
                        services["llm"] = ServiceStatus(
                            status="degraded",
                            message=f"Ollama is running but model '{settings.OLLAMA_MODEL}' not found. Available: {model_names}",
                        )
                else:
                    services["llm"] = ServiceStatus(status="unhealthy", message="Ollama returned non-200")
                    overall_healthy = False
        except Exception as e:
            services["llm"] = ServiceStatus(status="unhealthy", message=f"Cannot reach Ollama: {e}")
            overall_healthy = False
    else:
        # For OpenAI, we just check that the key is set
        if settings.OPENAI_API_KEY:
            services["llm"] = ServiceStatus(status="healthy", message="OpenAI API key is configured")
        else:
            services["llm"] = ServiceStatus(status="unhealthy", message="OpenAI API key is not set")
            overall_healthy = False

    return HealthResponse(
        status="healthy" if overall_healthy else "degraded",
        privacy_mode=settings.is_privacy_mode,
        services=services,
    )
