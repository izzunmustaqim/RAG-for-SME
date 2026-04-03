"""ChromaDB Vector Store Client Wrapper.

Manages connection to ChromaDB server, collection CRUD,
and similarity search with metadata filtering.

Uses ChromaDB native client directly with LangChain embeddings
to avoid serialization issues with the LangChain-Chroma wrapper.
"""

import uuid
import chromadb
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from app.config import get_settings
from app.utils import logger

_chroma_client = None


def get_chroma_client() -> chromadb.HttpClient:
    """Get or create the ChromaDB HTTP client singleton."""
    global _chroma_client
    if _chroma_client is None:
        settings = get_settings()
        _chroma_client = chromadb.HttpClient(
            host=settings.CHROMA_HOST,
            port=settings.CHROMA_PORT,
        )
        logger.info(f"Connected to ChromaDB at {settings.CHROMA_HOST}:{settings.CHROMA_PORT}")
    return _chroma_client


def _get_or_create_collection(collection_name: str):
    """Get or create a native ChromaDB collection."""
    client = get_chroma_client()
    return client.get_or_create_collection(name=collection_name)


def add_documents_to_collection(
    collection_name: str,
    documents: list[Document],
    embedding_function: Embeddings,
) -> int:
    """Add documents to a ChromaDB collection.

    Uses the native ChromaDB client and computes embeddings separately
    via the LangChain embedding model to avoid '_type' serialization bugs.

    Args:
        collection_name: Target collection name.
        documents: List of LangChain Document objects with metadata.
        embedding_function: LangChain embedding function to vectorize documents.

    Returns:
        int: Number of documents added.
    """
    collection = _get_or_create_collection(collection_name)

    # Extract texts and compute embeddings via LangChain embedding model
    texts = [doc.page_content for doc in documents]
    metadatas = [doc.metadata for doc in documents]
    ids = [str(uuid.uuid4()) for _ in documents]

    # Compute embeddings using the LangChain embedding function directly
    embeddings = embedding_function.embed_documents(texts)

    # Add to ChromaDB using the native client
    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=texts,
        metadatas=metadatas,
    )

    logger.info(f"Added {len(documents)} chunks to collection '{collection_name}'")
    return len(documents)


def similarity_search(
    collection_name: str,
    query: str,
    embedding_function: Embeddings,
    top_k: int = 5,
    filter_metadata: dict | None = None,
) -> list[tuple[Document, float]]:
    """Search for similar documents in a collection.

    Uses the native ChromaDB client and computes the query embedding
    separately via the LangChain embedding model.

    Args:
        collection_name: Collection to search.
        query: Search query string.
        embedding_function: Embedding function for query vectorization.
        top_k: Number of results to return.
        filter_metadata: Optional metadata filter dict.

    Returns:
        List of (Document, relevance_score) tuples.
    """
    try:
        client = get_chroma_client()
        collection = client.get_collection(name=collection_name)
    except Exception as e:
        logger.warning(f"Collection '{collection_name}' not found: {e}")
        return []

    # Compute query embedding via LangChain embedding function
    query_embedding = embedding_function.embed_query(query)

    # Build query kwargs
    query_kwargs = {
        "query_embeddings": [query_embedding],
        "n_results": top_k,
        "include": ["documents", "metadatas", "distances"],
    }
    if filter_metadata:
        query_kwargs["where"] = filter_metadata

    results = collection.query(**query_kwargs)

    # Convert to LangChain Document + score tuples
    docs_with_scores = []
    if results and results["ids"] and results["ids"][0]:
        for i, doc_id in enumerate(results["ids"][0]):
            doc = Document(
                page_content=results["documents"][0][i],
                metadata=results["metadatas"][0][i] if results["metadatas"] else {},
            )
            # ChromaDB returns distances; convert to similarity score (1 - distance)
            distance = results["distances"][0][i] if results["distances"] else 0.0
            score = max(0.0, 1.0 - distance)
            docs_with_scores.append((doc, score))

    logger.info(f"Search in '{collection_name}': query='{query[:50]}...' returned {len(docs_with_scores)} results")
    return docs_with_scores


def delete_collection(collection_name: str):
    """Delete an entire ChromaDB collection."""
    client = get_chroma_client()
    try:
        client.delete_collection(name=collection_name)
        logger.info(f"Deleted collection '{collection_name}'")
    except Exception as e:
        logger.warning(f"Could not delete collection '{collection_name}': {e}")


def delete_documents_by_source(
    collection_name: str,
    source_filename: str,
    embedding_function: Embeddings,
):
    """Delete all chunks from a specific source document."""
    try:
        client = get_chroma_client()
        collection = client.get_collection(name=collection_name)
    except Exception as e:
        logger.warning(f"Collection '{collection_name}' not found for deletion: {e}")
        return

    # Get IDs of documents matching the source
    results = collection.get(where={"source": source_filename})
    if results and results["ids"]:
        collection.delete(ids=results["ids"])
        logger.info(f"Deleted {len(results['ids'])} chunks from source '{source_filename}'")


def check_health() -> bool:
    """Check if ChromaDB is reachable."""
    try:
        client = get_chroma_client()
        client.heartbeat()
        return True
    except Exception:
        return False
