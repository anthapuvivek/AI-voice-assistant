"""
rag/vector_store.py
----------------------
Step 3 of the RAG ingestion pipeline, and the storage layer for the
whole app: wraps ChromaDB through LangChain's Chroma integration.

- get_vector_store() -> opens (or creates) the persistent Chroma
  collection on disk at CHROMA_DIR.
- add_documents()     -> embeds new chunks and writes them into it.

Because the store is persistent, embeddings survive server restarts —
you don't need to re-upload PDFs every time you restart uvicorn.
"""

import logging
from typing import List

from langchain_chroma import Chroma
from langchain_core.documents import Document

from config import CHROMA_DIR, CHROMA_COLLECTION_NAME
from rag.embeddings import get_embedding_function

logger = logging.getLogger("rag.vector_store")

_vector_store = None  # cached singleton


def get_vector_store() -> Chroma:
    """Returns a singleton Chroma vector store persisted at CHROMA_DIR."""
    global _vector_store
    if _vector_store is None:
        logger.info(f"Opening Chroma store at '{CHROMA_DIR}' (collection='{CHROMA_COLLECTION_NAME}')")
        _vector_store = Chroma(
            collection_name=CHROMA_COLLECTION_NAME,
            embedding_function=get_embedding_function(),
            persist_directory=CHROMA_DIR,
        )
    return _vector_store


def add_documents(chunks: List[Document]) -> None:
    """Embeds the given chunks and writes them into the vector store."""
    store = get_vector_store()
    store.add_documents(chunks)
    logger.info(f"Added {len(chunks)} chunk(s) to vector store")
