"""SQLAlchemy database models and session management."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Text, DateTime, ForeignKey, create_engine
from sqlalchemy.orm import DeclarativeBase, relationship, sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker


class Base(DeclarativeBase):
    """SQLAlchemy declarative base."""
    pass


class Collection(Base):
    """Document collection (e.g., 'Legal Contracts', 'HR Policies')."""
    __tablename__ = "collections"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    documents = relationship("Document", back_populates="collection", cascade="all, delete-orphan")

    @property
    def document_count(self) -> int:
        return len(self.documents) if self.documents else 0


class Document(Base):
    """Uploaded document metadata."""
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    collection_id = Column(String, ForeignKey("collections.id"), nullable=True)
    status = Column(String(20), default="processing")  # processing, ready, error
    chunk_count = Column(Integer, default=0)
    file_size_bytes = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    collection = relationship("Collection", back_populates="documents")


class ChatConversation(Base):
    """Chat conversation session."""
    __tablename__ = "chat_conversations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(200), default="New Conversation")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    messages = relationship("ChatMessage", back_populates="conversation", cascade="all, delete-orphan", order_by="ChatMessage.created_at")


class ChatMessage(Base):
    """Individual chat message."""
    __tablename__ = "chat_messages"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    conversation_id = Column(String, ForeignKey("chat_conversations.id"), nullable=False)
    role = Column(String(20), nullable=False)  # "user" or "assistant"
    content = Column(Text, nullable=False)
    sources_json = Column(Text, nullable=True)  # JSON-serialized source references
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    conversation = relationship("ChatConversation", back_populates="messages")


# =============================================================================
# Database Session Management
# =============================================================================

_async_engine = None
_async_session_factory = None


async def init_database(database_url: str):
    """Initialize the async database engine and create all tables."""
    global _async_engine, _async_session_factory

    _async_engine = create_async_engine(database_url, echo=False)
    _async_session_factory = async_sessionmaker(_async_engine, class_=AsyncSession, expire_on_commit=False)

    async with _async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db_session() -> AsyncSession:
    """Get an async database session."""
    if _async_session_factory is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")
    async with _async_session_factory() as session:
        yield session


async def close_database():
    """Close the database engine."""
    global _async_engine
    if _async_engine:
        await _async_engine.dispose()
