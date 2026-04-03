"""Chat API — Endpoints for conversational RAG queries."""

import json
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_db_session
from app.models.schemas import ChatRequest, ChatResponse, ChatSource
from app.services.chat_service import chat, get_conversations, get_conversation_messages
from app.utils import logger

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db_session),
):
    """Send a message and get a RAG-powered response.

    The system retrieves relevant document chunks from the knowledge base
    and generates a grounded answer with source citations.
    """
    result = await chat(
        db=db,
        query=request.query,
        collection_id=request.collection_id,
        conversation_id=request.conversation_id,
    )

    return ChatResponse(
        answer=result["answer"],
        sources=[ChatSource(**s) for s in result["sources"]],
        conversation_id=result["conversation_id"],
        privacy_mode=result["privacy_mode"],
    )


@router.get("/conversations")
async def list_conversations(db: AsyncSession = Depends(get_db_session)):
    """List all chat conversations."""
    conversations = await get_conversations(db)
    return [
        {
            "id": c.id,
            "title": c.title,
            "created_at": c.created_at.isoformat(),
            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        }
        for c in conversations
    ]


@router.get("/conversations/{conversation_id}/messages")
async def get_messages(
    conversation_id: str,
    db: AsyncSession = Depends(get_db_session),
):
    """Get all messages in a conversation."""
    messages = await get_conversation_messages(db, conversation_id)
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "sources": json.loads(m.sources_json) if m.sources_json else [],
            "created_at": m.created_at.isoformat(),
        }
        for m in messages
    ]


@router.websocket("/ws")
async def websocket_chat(websocket: WebSocket):
    """WebSocket endpoint for streaming chat responses."""
    await websocket.accept()
    logger.info("WebSocket connection established")

    try:
        while True:
            data = await websocket.receive_json()
            query = data.get("query", "")
            collection_id = data.get("collection_id")
            conversation_id = data.get("conversation_id")

            if not query:
                await websocket.send_json({"error": "Empty query"})
                continue

            # For now, use the synchronous chat and send the full response
            # In a future iteration, this can stream token-by-token
            from app.models.database import _async_session_factory
            async with _async_session_factory() as db:
                result = await chat(
                    db=db,
                    query=query,
                    collection_id=collection_id,
                    conversation_id=conversation_id,
                )

            await websocket.send_json({
                "type": "response",
                "answer": result["answer"],
                "sources": result["sources"],
                "conversation_id": result["conversation_id"],
                "privacy_mode": result["privacy_mode"],
            })

    except WebSocketDisconnect:
        logger.info("WebSocket connection closed")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            await websocket.send_json({"error": str(e)})
        except Exception:
            pass
