"""Pydantic schemas for API request/response models."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# =============================================================================
# Chat Schemas
# =============================================================================

class ChatRequest(BaseModel):
    """Chat message request."""
    query: str = Field(..., min_length=1, max_length=5000, description="User question")
    collection_id: Optional[str] = Field(default=None, description="Filter by collection")
    conversation_id: Optional[str] = Field(default=None, description="Continue existing conversation")


class ChatSource(BaseModel):
    """Source document reference returned with chat response."""
    filename: str
    page_number: int
    chunk_text: str
    relevance_score: float


class ChatResponse(BaseModel):
    """Chat message response."""
    answer: str
    sources: list[ChatSource] = []
    conversation_id: str
    privacy_mode: bool


# =============================================================================
# Document Schemas
# =============================================================================

class DocumentInfo(BaseModel):
    """Document metadata."""
    id: str
    filename: str
    collection_id: Optional[str] = None
    collection_name: Optional[str] = None
    status: str  # "processing", "ready", "error"
    chunk_count: int = 0
    file_size_bytes: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentUploadResponse(BaseModel):
    """Response after uploading a document."""
    id: str
    filename: str
    status: str
    message: str


class DocumentStatusResponse(BaseModel):
    """Document processing status."""
    id: str
    filename: str
    status: str
    chunk_count: int
    message: str


# =============================================================================
# Collection Schemas
# =============================================================================

class CollectionCreate(BaseModel):
    """Create a new document collection."""
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)


class CollectionInfo(BaseModel):
    """Collection metadata."""
    id: str
    name: str
    description: str
    document_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


# =============================================================================
# Health Schemas
# =============================================================================

class ServiceStatus(BaseModel):
    """Individual service health status."""
    status: str  # "healthy", "unhealthy", "degraded"
    message: str = ""


class HealthResponse(BaseModel):
    """System health check response."""
    status: str  # "healthy", "degraded", "unhealthy"
    privacy_mode: bool
    services: dict[str, ServiceStatus]
