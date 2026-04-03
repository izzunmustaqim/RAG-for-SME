"""RAG Pipeline — Retrieval-Augmented Generation using LangChain LCEL.

This is the core intelligence: takes a user query, retrieves relevant document
chunks from ChromaDB, and generates a grounded answer with source citations.
"""

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from langchain_core.documents import Document

from app.config import get_settings
from app.core.llm_provider import get_llm, get_embeddings
from app.core.vector_store import similarity_search
from app.utils import logger


# =============================================================================
# System Prompt — Instructs the LLM on how to behave
# =============================================================================

SYSTEM_PROMPT = """You are a helpful knowledge base assistant for a business organization.
Your role is to answer questions based ONLY on the provided context documents.

RULES:
1. Answer the question using ONLY the information from the provided context.
2. If the context does not contain enough information to answer, say: "I don't have enough information in the knowledge base to answer this question."
3. Always cite your sources by mentioning the document name and page number.
4. Be concise, professional, and accurate.
5. If asked about topics not covered in the context, do NOT make up information.
6. Format your responses clearly using paragraphs and bullet points when appropriate.

CONTEXT FROM KNOWLEDGE BASE:
{context}
"""

RAG_PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    MessagesPlaceholder(variable_name="chat_history", optional=True),
    ("human", "{question}"),
])


# =============================================================================
# Helper Functions
# =============================================================================

def format_docs(docs: list[tuple[Document, float]]) -> str:
    """Format retrieved documents into a context string for the LLM.

    Args:
        docs: List of (Document, relevance_score) tuples.

    Returns:
        Formatted context string with source attribution.
    """
    if not docs:
        return "No relevant documents found."

    formatted = []
    for i, (doc, score) in enumerate(docs, 1):
        source = doc.metadata.get("source", "Unknown")
        page = doc.metadata.get("page_number", "?")
        formatted.append(
            f"[Source {i}: {source}, Page {page}]\n{doc.page_content}\n"
        )
    return "\n---\n".join(formatted)


def extract_sources(docs: list[tuple[Document, float]]) -> list[dict]:
    """Extract source metadata from retrieved documents.

    Args:
        docs: List of (Document, relevance_score) tuples.

    Returns:
        List of source dicts with filename, page, text preview, and score.
    """
    sources = []
    for doc, score in docs:
        sources.append({
            "filename": doc.metadata.get("source", "Unknown"),
            "page_number": doc.metadata.get("page_number", 0),
            "chunk_text": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
            "relevance_score": round(float(score), 4),
        })
    return sources


# =============================================================================
# Main RAG Query Function
# =============================================================================

async def query_rag(
    question: str,
    collection_id: str | None = None,
    chat_history: list | None = None,
) -> dict:
    """Execute the full RAG pipeline: retrieve → generate → return with sources.

    Args:
        question: User's question.
        collection_id: Optional collection to search within.
        chat_history: Optional list of previous messages for context.

    Returns:
        Dict with 'answer', 'sources', and metadata.
    """
    settings = get_settings()

    logger.info(f"RAG query: '{question[:80]}...' (collection={collection_id})")

    # Step 1: Get embedding function and retrieve relevant documents
    embedding_fn = get_embeddings()
    collection_name = f"collection_{collection_id}" if collection_id else "default_collection"

    try:
        retrieved_docs = similarity_search(
            collection_name=collection_name,
            query=question,
            embedding_function=embedding_fn,
            top_k=settings.TOP_K_RESULTS,
        )
    except Exception as e:
        logger.warning(f"Retrieval failed: {e}. Returning empty context.")
        retrieved_docs = []

    # Step 2: Format context and extract sources
    context = format_docs(retrieved_docs)
    sources = extract_sources(retrieved_docs)

    # Step 3: Build and invoke the LLM chain
    llm = get_llm()

    chain = RAG_PROMPT | llm | StrOutputParser()

    # Build input dict
    chain_input = {
        "context": context,
        "question": question,
    }

    if chat_history:
        chain_input["chat_history"] = chat_history

    answer = await chain.ainvoke(chain_input)

    logger.info(f"RAG response generated: {len(answer)} chars, {len(sources)} sources")

    return {
        "answer": answer,
        "sources": sources,
        "privacy_mode": settings.is_privacy_mode,
    }
