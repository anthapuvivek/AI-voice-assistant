"""
routes/upload.py
------------------
Handles PDF uploads and feeds them into the RAG ingestion pipeline:

    PDF file -> pdf_loader -> text_splitter -> vector_store (embeds + saves to ChromaDB)

After this runs once for a file, POST /chat/ with use_rag=true can
answer questions about that PDF's content.
"""

import logging
import os
import shutil
import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile

from config import UPLOAD_DIR
from rag.pdf_loader import load_pdf
from rag.text_splitter import split_documents
from rag.vector_store import add_documents

logger = logging.getLogger("routes.upload")
router = APIRouter()

ALLOWED_EXTENSION = ".pdf"


@router.post("/")
async def upload_pdf(file: UploadFile = File(...)):
    """
    POST /upload/
    Form-data field: file=<your.pdf>

    Returns: { "filename": "...", "chunks_indexed": N, "message": "..." }
    """
    if not file.filename.lower().endswith(ALLOWED_EXTENSION):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    # Prefix with a random hex so two uploads with the same filename
    # never overwrite each other on disk.
    safe_name = f"{uuid.uuid4().hex}_{file.filename}"
    save_path = os.path.join(UPLOAD_DIR, safe_name)

    try:
        # Stream the uploaded file straight to disk
        with open(save_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.info(f"Saved upload to {save_path}")

        # 1. Extract text from the PDF (one Document per page)
        documents = load_pdf(save_path)

        # 2. Split pages into small overlapping chunks
        chunks = split_documents(documents)

        # 3. Embed each chunk and store it in ChromaDB
        add_documents(chunks)

        return {
            "filename": file.filename,
            "chunks_indexed": len(chunks),
            "message": "PDF processed and indexed successfully",
        }

    except Exception as exc:
        logger.exception("Upload/ingestion failed")
        raise HTTPException(status_code=500, detail=f"Upload failed: {exc}")
