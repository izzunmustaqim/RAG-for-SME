"""Chat Service — Orchestrates chat flow with conversation history."""

import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_core.messages import HumanMessage, AIMessage

from app.models.database import ChatConversation, ChatMessage
from app.core.rag_pipeline import query_rag
from app.utils import logger


async def get_or_create_conversation(
    db: AsyncSession,
    conversation_id: str | None = None,
) -> ChatConversation:
    """Get existing conversation or create a new one."""
    if conversation_id:
        result = await db.execute(
            select(ChatConversation).where(ChatConversation.id == conversation_id)
        )
        conversation = result.scalar_one_or_none()
        if conversation:
            return conversation

    # Create new conversation
    conversation = ChatConversation(id=str(uuid.uuid4()))
    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)
    return conversation


async def get_chat_history(
    db: AsyncSession,
    conversation_id: str,
    max_messages: int = 10,
) -> list:
    """Load recent chat history as LangChain message objects."""
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conversation_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(max_messages)
    )
    messages = list(reversed(result.scalars().all()))

    history = []
    for msg in messages:
        if msg.role == "user":
            history.append(HumanMessage(content=msg.content))
        else:
            history.append(AIMessage(content=msg.content))

    return history


async def save_message(
    db: AsyncSession,
    conversation_id: str,
    role: str,
    content: str,
    sources: list | None = None,
):
    """Save a chat message to the database."""
    message = ChatMessage(
        conversation_id=conversation_id,
        role=role,
        content=content,
        sources_json=json.dumps(sources) if sources else None,
    )
    db.add(message)
    await db.commit()


async def chat(
    db: AsyncSession,
    query: str,
    collection_id: str | None = None,
    conversation_id: str | None = None,
) -> dict:
    """Full chat flow: load history → RAG query → save → return response.

    Args:
        db: Database session.
        query: User's question.
        collection_id: Optional collection to search.
        conversation_id: Optional existing conversation to continue.

    Returns:
        Dict with answer, sources, conversation_id, and privacy_mode.
    """
    # Step 1: Get or create conversation
    conversation = await get_or_create_conversation(db, conversation_id)

    # Step 2: Load chat history
    chat_history = await get_chat_history(db, conversation.id)

    # Step 3: Save user message
    await save_message(db, conversation.id, "user", query)

    # Step 4: Run RAG pipeline
    result = await query_rag(
        question=query,
        collection_id=collection_id,
        chat_history=chat_history if chat_history else None,
    )

    # Step 5: Save assistant response
    await save_message(db, conversation.id, "assistant", result["answer"], result["sources"])

    # Step 6: Update conversation title (use first query as title)
    if not chat_history:  # First message in conversation
        conversation.title = query[:100]
        await db.commit()

    return {
        "answer": result["answer"],
        "sources": result["sources"],
        "conversation_id": conversation.id,
        "privacy_mode": result["privacy_mode"],
    }


async def get_conversations(db: AsyncSession) -> list[ChatConversation]:
    """Get all conversations, most recent first."""
    result = await db.execute(
        select(ChatConversation).order_by(ChatConversation.updated_at.desc())
    )
    return list(result.scalars().all())


async def get_conversation_messages(
    db: AsyncSession,
    conversation_id: str,
) -> list[ChatMessage]:
    """Get all messages in a conversation."""
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conversation_id)
        .order_by(ChatMessage.created_at.asc())
    )
    return list(result.scalars().all())
