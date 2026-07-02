"""
rag/text_splitter.py
-----------------------
Step 2 of the RAG ingestion pipeline: break long page texts into
smaller, overlapping chunks.

Why chunk at all? Embedding models and retrieval work best on
focused, paragraph-sized pieces of text — embedding an entire page (or
PDF) as one vector blurs together too many unrelated ideas, which
hurts retrieval accuracy. Overlap (CHUNK_OVERLAP) keeps sentences that
straddle a chunk boundary from losing context.
"""

import logging
from typing import List

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import CHUNK_SIZE, CHUNK_OVERLAP

logger = logging.getLogger("rag.text_splitter")


def split_documents(documents: List[Document]) -> List[Document]:
    """
    Splits documents into ~CHUNK_SIZE-character chunks, with
    CHUNK_OVERLAP characters shared between consecutive chunks.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    logger.info(f"Split {len(documents)} document(s) into {len(chunks)} chunk(s)")
    return chunks
