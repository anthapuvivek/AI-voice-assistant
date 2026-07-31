# routes/upload.py
import logging
import os
import shutil
import uuid
from fastapi import APIRouter, File, HTTPException, UploadFile, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List

from config import UPLOAD_DIR
from database import get_db, SessionLocal
from models import Document as DocumentModel
from rag.pdf_loader import load_pdf
from rag.text_splitter import split_documents
from rag.vector_store import add_documents, get_vector_store

logger = logging.getLogger("routes.upload")
router = APIRouter()

ALLOWED_EXTENSION = ".pdf"


def process_pdf_background(doc_id: str, save_path: str, filename: str):
    """
    Background worker function to load, split, and ingest PDF into ChromaDB.
    Updates the database with chunk counts.
    """
    logger.info(f"Background indexing started for Doc={doc_id} | Path={save_path}")
    db = SessionLocal()
    try:
        # 1. Extract text from PDF
        documents = load_pdf(save_path)
        
        # 2. Split pages into overlapping chunks
        chunks = split_documents(documents)
        
        # 3. Add custom metadata to hide absolute filepaths
        # This fixes the security disclosure bug.
        for chunk in chunks:
            chunk.metadata["source"] = filename
            chunk.metadata["doc_id"] = doc_id

        # 4. Embed chunks and save to Chroma
        add_documents(chunks)
        
        # 5. Update Database chunks count
        doc = db.query(DocumentModel).filter(DocumentModel.id == doc_id).first()
        if doc:
            doc.chunks_count = len(chunks)
            db.commit()
            logger.info(f"Background indexing complete for Doc={doc_id}. {len(chunks)} chunks ingested.")
            
    except Exception as exc:
        logger.exception(f"Background indexing failed for Doc={doc_id}")
    finally:
        db.close()


@router.post("/")
async def upload_pdf(
    background_tasks: BackgroundTasks, 
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
):
    """
    POST /upload/
    Uploads a PDF file, saves it to disk, inserts database metadata, 
    and spawns a background indexing task.
    """
    if not file.filename.lower().endswith(ALLOWED_EXTENSION):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    # Save to disk with unique prefix
    doc_id = uuid.uuid4().hex
    safe_name = f"{doc_id}_{file.filename}"
    save_path = os.path.join(UPLOAD_DIR, safe_name)

    try:
        # Stream file to disk
        with open(save_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.info(f"Saved uploaded file to {save_path}")

        # Insert metadata record with chunks_count = 0 (processed in background)
        db_doc = DocumentModel(
            id=doc_id,
            filename=file.filename,
            stored_name=safe_name,
            chunks_count=0
        )
        db.add(db_doc)
        db.commit()

        # Enqueue ingestion process to background task thread (non-blocking)
        background_tasks.add_task(process_pdf_background, doc_id, save_path, file.filename)

        return {
            "id": doc_id,
            "filename": file.filename,
            "message": "File uploaded successfully. Indexing started in background.",
        }

    except Exception as exc:
        logger.exception("Upload process failed")
        if os.path.exists(save_path):
            os.remove(save_path)
        raise HTTPException(status_code=500, detail=f"Upload failed: {exc}")


@router.get("/")
def list_documents(db: Session = Depends(get_db)):
    """
    GET /upload/
    Lists all uploaded documents and their ingestion status.
    """
    docs = db.query(DocumentModel).order_by(DocumentModel.upload_date.desc()).all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "chunks_count": d.chunks_count,
            "upload_date": d.upload_date.isoformat()
        }
        for d in docs
    ]


@router.delete("/{doc_id}")
def delete_document(doc_id: str, db: Session = Depends(get_db)):
    """
    DELETE /upload/{doc_id}
    Removes the document from disk, removes associated chunks from ChromaDB, 
    and deletes its database metadata.
    """
    doc = db.query(DocumentModel).filter(DocumentModel.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    try:
        # 1. Remove from local uploads folder
        file_path = os.path.join(UPLOAD_DIR, doc.stored_name)
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Removed document from storage: {file_path}")

        # 2. Delete vectors from Chroma using metadata filter
        try:
            store = get_vector_store()
            store.delete(where={"doc_id": doc_id})
            logger.info(f"Removed chunks for Doc={doc_id} from vector database")
        except Exception as v_err:
            logger.warning(f"Vector delete warning (might be empty collection): {v_err}")

        # 3. Delete metadata record from PostgreSQL
        db.delete(doc)
        db.commit()

        return {"status": "success", "message": f"Document '{doc.filename}' deleted successfully"}
    
    except Exception as exc:
        logger.exception(f"Deletion failed for Doc={doc_id}")
        raise HTTPException(status_code=500, detail=f"Deletion failed: {exc}")


@router.post("/rebuild")
def rebuild_knowledge_base(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    POST /upload/rebuild
    Clears all vectors in ChromaDB and queues a rebuild task 
    for all active documents stored on disk.
    """
    docs = db.query(DocumentModel).all()
    if not docs:
        return {"status": "success", "message": "No documents found to rebuild."}

    try:
        # Clear Chroma DB vectors by deleting based on list of doc_ids
        store = get_vector_store()
        for doc in docs:
            try:
                store.delete(where={"doc_id": doc.id})
            except Exception:
                pass
        logger.info("Cleared all vectors for index rebuild")

        # Spawn background processing tasks for all files
        for doc in docs:
            file_path = os.path.join(UPLOAD_DIR, doc.stored_name)
            if os.path.exists(file_path):
                background_tasks.add_task(process_pdf_background, doc.id, file_path, doc.filename)
            else:
                logger.warning(f"File missing on disk during rebuild: {file_path}")

        return {
            "status": "success",
            "message": f"Reindexing queued for {len(docs)} documents in the background."
        }
    except Exception as exc:
        logger.exception("Rebuild knowledge base failed")
        raise HTTPException(status_code=500, detail=f"Rebuild failed: {exc}")
