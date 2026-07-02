"""
rag/pdf_loader.py
-------------------
Step 1 of the RAG ingestion pipeline: turn a PDF file on disk into a
list of LangChain `Document` objects — one per page — each holding the
page's raw text plus metadata (source file path, page number).
"""

import logging
from typing import List

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

logger = logging.getLogger("rag.pdf_loader")


def load_pdf(file_path: str) -> List[Document]:
    """
    Reads a PDF from disk and returns one Document per page.
    Raises ValueError if no text could be extracted (e.g. a scanned
    image-only PDF with no OCR).
    """
    logger.info(f"Loading PDF: {file_path}")
    loader = PyPDFLoader(file_path)
    documents = loader.load()

    if not documents:
        raise ValueError("No content could be extracted from this PDF")

    logger.info(f"Loaded {len(documents)} page(s) from {file_path}")
    return documents
