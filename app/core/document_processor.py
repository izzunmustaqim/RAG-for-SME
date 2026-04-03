"""Document Processing Pipeline.

Handles: PDF Loading → Text Chunking → Metadata Enrichment → Embedding → Storage.
Uses PyMuPDF for fast text extraction with fallback strategies.
"""

import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import fitz  # PyMuPDF
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from app.config import get_settings
from app.core.llm_provider import get_embeddings
from app.core.vector_store import add_documents_to_collection
from app.utils import logger


def extract_text_from_pdf(file_path: str) -> list[dict]:
    """Extract text from a PDF file, page by page.

    Args:
        file_path: Path to the PDF file.

    Returns:
        List of dicts with 'page_number' and 'text' keys.
    """
    pages = []
    try:
        doc = fitz.open(file_path)
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text")
            if text.strip():
                pages.append({
                    "page_number": page_num + 1,
                    "text": text.strip(),
                })
        doc.close()
        logger.info(f"Extracted text from {len(pages)} pages of '{Path(file_path).name}'")
    except Exception as e:
        logger.error(f"Failed to extract text from '{file_path}': {e}")
        raise

    return pages


def chunk_documents(
    pages: list[dict],
    source_filename: str,
    document_id: str,
    collection_id: str | None = None,
) -> list[Document]:
    """Split extracted pages into chunks with metadata.

    Args:
        pages: List of page dicts from extract_text_from_pdf.
        source_filename: Original filename for metadata.
        document_id: Database document ID.
        collection_id: Optional collection ID.

    Returns:
        List of LangChain Document objects with metadata.
    """
    settings = get_settings()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    all_chunks = []
    chunk_index = 0

    for page_data in pages:
        page_text = page_data["text"]
        page_number = page_data["page_number"]

        # Split page text into chunks
        text_chunks = splitter.split_text(page_text)

        for chunk_text in text_chunks:
            doc = Document(
                page_content=chunk_text,
                metadata={
                    "source": source_filename,
                    "document_id": document_id,
                    "page_number": page_number,
                    "chunk_index": chunk_index,
                    "collection_id": collection_id or "default",
                    "upload_date": datetime.now(timezone.utc).isoformat(),
                },
            )
            all_chunks.append(doc)
            chunk_index += 1

    logger.info(
        f"Chunked '{source_filename}': {len(pages)} pages → {len(all_chunks)} chunks "
        f"(size={settings.CHUNK_SIZE}, overlap={settings.CHUNK_OVERLAP})"
    )
    return all_chunks


def process_document(
    file_path: str,
    document_id: str,
    filename: str,
    collection_id: str | None = None,
) -> int:
    """Full document processing pipeline: extract → chunk → embed → store.

    Args:
        file_path: Path to the uploaded PDF file.
        document_id: Database document ID.
        filename: Original filename.
        collection_id: Optional collection to add to.

    Returns:
        int: Number of chunks created and stored.
    """
    logger.info(f"Processing document: '{filename}' (id={document_id})")

    # Step 1: Extract text from PDF
    pages = extract_text_from_pdf(file_path)
    if not pages:
        raise ValueError(f"No text could be extracted from '{filename}'. The PDF may be scanned/image-based.")

    # Step 2: Chunk the text with metadata
    chunks = chunk_documents(pages, filename, document_id, collection_id)

    # Step 3: Get embedding function
    embedding_fn = get_embeddings()

    # Step 4: Store in ChromaDB
    collection_name = f"collection_{collection_id}" if collection_id else "default_collection"
    add_documents_to_collection(collection_name, chunks, embedding_fn)

    logger.info(f"✅ Document '{filename}' processed: {len(chunks)} chunks stored in '{collection_name}'")
    return len(chunks)
