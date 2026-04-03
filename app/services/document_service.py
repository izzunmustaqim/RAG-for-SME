"""Document Service — Manages document lifecycle (upload, process, delete)."""

import os
import uuid
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.database import Document, Collection
from app.core.document_processor import process_document
from app.core.vector_store import delete_documents_by_source, delete_collection
from app.core.llm_provider import get_embeddings
from app.utils import logger


UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


async def save_uploaded_file(file_content: bytes, filename: str) -> tuple[str, str]:
    """Save uploaded file to disk.

    Returns:
        Tuple of (document_id, file_path).
    """
    doc_id = str(uuid.uuid4())
    safe_filename = f"{doc_id}_{filename}"
    file_path = UPLOAD_DIR / safe_filename
    file_path.write_bytes(file_content)
    logger.info(f"Saved uploaded file: {safe_filename} ({len(file_content)} bytes)")
    return doc_id, str(file_path)


async def create_document_record(
    db: AsyncSession,
    doc_id: str,
    filename: str,
    file_path: str,
    file_size: int,
    collection_id: str | None = None,
) -> Document:
    """Create a document record in the database."""
    doc = Document(
        id=doc_id,
        filename=filename,
        file_path=file_path,
        collection_id=collection_id,
        file_size_bytes=file_size,
        status="processing",
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    return doc


async def process_document_background(
    doc_id: str,
    file_path: str,
    filename: str,
    collection_id: str | None,
    database_url: str,
):
    """Background task to process a document (extract, chunk, embed, store).

    This runs in a background thread, so we create our own DB session.
    """
    from app.models.database import Base
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    try:
        chunk_count = process_document(
            file_path=file_path,
            document_id=doc_id,
            filename=filename,
            collection_id=collection_id,
        )

        # Update document status in DB
        async with session_factory() as session:
            result = await session.execute(select(Document).where(Document.id == doc_id))
            doc = result.scalar_one()
            doc.status = "ready"
            doc.chunk_count = chunk_count
            await session.commit()

        logger.info(f"✅ Document '{filename}' processing complete: {chunk_count} chunks")

    except Exception as e:
        logger.error(f"❌ Document '{filename}' processing failed: {e}")
        async with session_factory() as session:
            result = await session.execute(select(Document).where(Document.id == doc_id))
            doc = result.scalar_one()
            doc.status = "error"
            doc.error_message = str(e)
            await session.commit()
    finally:
        await engine.dispose()


async def get_all_documents(db: AsyncSession) -> list[Document]:
    """Get all documents."""
    result = await db.execute(
        select(Document).order_by(Document.created_at.desc())
    )
    return list(result.scalars().all())


async def get_document_by_id(db: AsyncSession, doc_id: str) -> Document | None:
    """Get a specific document by ID."""
    result = await db.execute(select(Document).where(Document.id == doc_id))
    return result.scalar_one_or_none()


async def delete_document(db: AsyncSession, doc_id: str) -> bool:
    """Delete a document and its vectors."""
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        return False

    # Delete vectors from ChromaDB
    try:
        collection_name = f"collection_{doc.collection_id}" if doc.collection_id else "default_collection"
        embedding_fn = get_embeddings()
        delete_documents_by_source(collection_name, doc.filename, embedding_fn)
    except Exception as e:
        logger.warning(f"Could not delete vectors for '{doc.filename}': {e}")

    # Delete file from disk
    try:
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
    except Exception as e:
        logger.warning(f"Could not delete file '{doc.file_path}': {e}")

    # Delete DB record
    await db.delete(doc)
    await db.commit()
    logger.info(f"Deleted document '{doc.filename}' (id={doc_id})")
    return True


# =============================================================================
# Collection Management
# =============================================================================

async def create_collection(db: AsyncSession, name: str, description: str = "") -> Collection:
    """Create a new document collection."""
    collection = Collection(name=name, description=description)
    db.add(collection)
    await db.commit()
    await db.refresh(collection)
    logger.info(f"Created collection '{name}' (id={collection.id})")
    return collection


async def get_all_collections(db: AsyncSession) -> list[Collection]:
    """Get all collections."""
    result = await db.execute(
        select(Collection).order_by(Collection.created_at.desc())
    )
    return list(result.scalars().all())


async def delete_collection_by_id(db: AsyncSession, collection_id: str) -> bool:
    """Delete a collection and all its documents/vectors."""
    result = await db.execute(select(Collection).where(Collection.id == collection_id))
    collection = result.scalar_one_or_none()
    if not collection:
        return False

    # Delete ChromaDB collection
    try:
        delete_collection(f"collection_{collection_id}")
    except Exception as e:
        logger.warning(f"Could not delete ChromaDB collection: {e}")

    # Delete all related files
    docs_result = await db.execute(select(Document).where(Document.collection_id == collection_id))
    for doc in docs_result.scalars().all():
        try:
            if os.path.exists(doc.file_path):
                os.remove(doc.file_path)
        except Exception:
            pass

    # Delete DB records (cascade will handle documents)
    await db.delete(collection)
    await db.commit()
    logger.info(f"Deleted collection '{collection.name}' and all its documents")
    return True
