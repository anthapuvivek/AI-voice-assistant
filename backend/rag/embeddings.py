"""
rag/embeddings.py
--------------------
Provides the embedding function used to turn text chunks (and search
queries) into numeric vectors. Uses Ollama's embedding model so the
chat model AND the embedding model both run locally through the same
Ollama server — no external API key needed.

NOTE: pull the embedding model once, before first use:
    ollama pull nomic-embed-text
"""

import logging

from langchain_ollama import OllamaEmbeddings

from config import OLLAMA_BASE_URL, OLLAMA_EMBED_MODEL

logger = logging.getLogger("rag.embeddings")

_embeddings = None  # cached singleton


def get_embedding_function() -> OllamaEmbeddings:
    """Returns a singleton embeddings instance (created once, reused after)."""
    global _embeddings
    if _embeddings is None:
        logger.info(f"Initializing OllamaEmbeddings | model={OLLAMA_EMBED_MODEL}")
        _embeddings = OllamaEmbeddings(
            model=OLLAMA_EMBED_MODEL,
            base_url=OLLAMA_BASE_URL,
        )
    return _embeddings
