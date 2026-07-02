"""
rag/rag_pipeline.py
----------------------
The final piece: ties the retriever + LLM together into
Retrieval-Augmented Generation.

Flow for get_rag_answer(query):
  1. Use the retriever to fetch the most relevant chunks for `query`.
  2. Stuff those chunks into a prompt as "context".
  3. Ask the LLM to answer using ONLY that context (reduces hallucination).
  4. Return the answer plus which source file(s) it came from.
"""

import logging

from langchain_core.prompts import ChatPromptTemplate

from llm import get_llm
from rag.retriever import get_retriever

logger = logging.getLogger("rag.rag_pipeline")

PROMPT = ChatPromptTemplate.from_template(
    """You are a helpful assistant. Answer the question using ONLY the
context below. If the answer isn't contained in the context, say you
don't know — do not make things up.

Context:
{context}

Question: {question}

Answer:"""
)


def get_rag_answer(query: str) -> dict:
    """
    Runs the full RAG pipeline for `query`.
    Returns: {"answer": str, "sources": [filename, ...]}
    """
    retriever = get_retriever()
    relevant_docs = retriever.invoke(query)

    if not relevant_docs:
        return {
            "answer": "I couldn't find anything relevant in the uploaded documents.",
            "sources": [],
        }

    context = "\n\n".join(doc.page_content for doc in relevant_docs)
    sources = sorted({doc.metadata.get("source", "unknown") for doc in relevant_docs})

    llm = get_llm()
    chain = PROMPT | llm
    response = chain.invoke({"context": context, "question": query})

    logger.info(f"RAG answer generated using {len(relevant_docs)} chunk(s)")
    return {"answer": response.content, "sources": sources}
