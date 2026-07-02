"""
routes/chat.py
---------------
Defines the /chat endpoints.

Two modes, chosen by the frontend via the `use_rag` flag:

1. Plain chat (use_rag=false) -> talks directly to the Ollama LLM,
   no document context. Good for general conversation / voice assistant.
2. RAG chat (use_rag=true)    -> retrieves relevant chunks from ChromaDB
   (built from uploaded PDFs) and uses them as context before answering.
"""

import logging
from typing import List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from llm import get_llm_response
from rag.rag_pipeline import get_rag_answer

logger = logging.getLogger("routes.chat")
router = APIRouter()


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="User's message")
    use_rag: bool = Field(False, description="If true, answer using uploaded PDFs as context")


class ChatResponse(BaseModel):
    answer: str
    sources: List[str] = []


@router.post("/", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest):
    """
    POST /chat/
    Body: { "message": "Hello", "use_rag": false }

    Returns: { "answer": "...", "sources": [...] }
    `sources` is only populated when use_rag=true (filenames the answer
    was drawn from); otherwise it's an empty list.
    """
    try:
        if payload.use_rag:
            result = get_rag_answer(payload.message)
            return ChatResponse(answer=result["answer"], sources=result["sources"])

        answer = get_llm_response(payload.message)
        return ChatResponse(answer=answer, sources=[])

    except Exception as exc:
        logger.exception("Chat endpoint failed")
        raise HTTPException(status_code=500, detail=f"Chat failed: {exc}")
