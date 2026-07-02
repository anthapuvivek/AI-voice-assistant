"""
rag/retriever.py
-------------------
Wraps the vector store as a LangChain "retriever" — an object whose
only job is: given a query string, return the top-k most similar
chunks already stored in ChromaDB. Under the hood this embeds the
query with the same embedding model used at ingestion time, then does
a similarity search.
"""

import logging

from config import RETRIEVER_TOP_K
from rag.vector_store import get_vector_store

logger = logging.getLogger("rag.retriever")


def get_retriever(k: int = RETRIEVER_TOP_K):
    """Returns a retriever configured to fetch the top-k most relevant chunks."""
    store = get_vector_store()
    return store.as_retriever(search_kwargs={"k": k})
