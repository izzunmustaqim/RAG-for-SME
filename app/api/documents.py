"""Document API — Upload, manage, and monitor documents."""

import asyncio
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.config import get_settings
from app.models.database import get_db_session
from app.models.schemas import DocumentUploadResponse, DocumentInfo, DocumentStatusResponse
from app.services.document_service import (
    save_uploaded_file,
    create_document_record,
    process_document_background,
    get_all_documents,
    get_document_by_id,
    delete_document,
)
from app.utils import logger

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    collection_id: Optional[str] = Form(default=None),
    db: AsyncSession = Depends(get_db_session),
):
    """Upload a PDF document for processing.

    The document is saved to disk and processing (extraction, chunking,
    embedding) runs in the background. Use the status endpoint to monitor
    processing progress.
    """
    settings = get_settings()

    # Validate file type
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    # Validate file size
    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size is {settings.MAX_UPLOAD_SIZE_MB}MB.",
        )

    # Save file to disk
    doc_id, file_path = await save_uploaded_file(content, file.filename)

    # Create database record
    await create_document_record(
        db=db,
        doc_id=doc_id,
        filename=file.filename,
        file_path=file_path,
        file_size=len(content),
        collection_id=collection_id,
    )

    # Trigger background processing
    background_tasks.add_task(
        asyncio.to_thread,
        _run_processing,
        doc_id, file_path, file.filename, collection_id, settings.DATABASE_URL,
    )

    logger.info(f"Document uploaded: '{file.filename}' (id={doc_id}, size={len(content)} bytes)")

    return DocumentUploadResponse(
        id=doc_id,
        filename=file.filename,
        status="processing",
        message="Document uploaded successfully. Processing in background.",
    )


def _run_processing(doc_id, file_path, filename, collection_id, database_url):
    """Synchronous wrapper for background processing."""
    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(
            process_document_background(doc_id, file_path, filename, collection_id, database_url)
        )
    finally:
        loop.close()


@router.get("", response_model=list[DocumentInfo])
async def list_documents(db: AsyncSession = Depends(get_db_session)):
    """List all uploaded documents."""
    documents = await get_all_documents(db)
    return [
        DocumentInfo(
            id=doc.id,
            filename=doc.filename,
            collection_id=doc.collection_id,
            collection_name=doc.collection.name if doc.collection else None,
            status=doc.status,
            chunk_count=doc.chunk_count,
            file_size_bytes=doc.file_size_bytes,
            created_at=doc.created_at,
        )
        for doc in documents
    ]


@router.get("/{document_id}", response_model=DocumentStatusResponse)
async def get_document_status(
    document_id: str,
    db: AsyncSession = Depends(get_db_session),
):
    """Get processing status of a specific document."""
    doc = await get_document_by_id(db, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    status_messages = {
        "processing": "Document is being processed...",
        "ready": f"Document ready. {doc.chunk_count} chunks indexed.",
        "error": f"Processing failed: {doc.error_message or 'Unknown error'}",
    }

    return DocumentStatusResponse(
        id=doc.id,
        filename=doc.filename,
        status=doc.status,
        chunk_count=doc.chunk_count,
        message=status_messages.get(doc.status, "Unknown status"),
    )


@router.delete("/{document_id}")
async def remove_document(
    document_id: str,
    db: AsyncSession = Depends(get_db_session),
):
    """Delete a document and its vectors from the knowledge base."""
    success = await delete_document(db, document_id)
    if not success:
        raise HTTPException(status_code=404, detail="Document not found.")

    return {"message": "Document deleted successfully.", "id": document_id}
