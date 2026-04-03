"""Test configuration and fixtures."""

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.models.database import init_database, close_database


@pytest_asyncio.fixture
async def client():
    """Create an async test client for the FastAPI app."""
    # Use in-memory SQLite for tests
    await init_database("sqlite+aiosqlite:///:memory:")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    await close_database()
