"""
llm.py
-------
Wrapper around Ollama using LangChain.
All LLM requests go through this file.
"""

import logging

from langchain_ollama import ChatOllama

from config import OLLAMA_BASE_URL, OLLAMA_MODEL

logger = logging.getLogger("llm")

_llm = None


def get_llm() -> ChatOllama:
    """
    Returns a singleton ChatOllama instance.
    Creates the model only once.
    """
    global _llm

    if _llm is None:
        logger.info(
            f"Initializing Ollama | Model={OLLAMA_MODEL} | URL={OLLAMA_BASE_URL}"
        )

        _llm = ChatOllama(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_BASE_URL,
            temperature=0.7,
        )

    return _llm


def get_llm_response(message: str) -> str:
    """
    Generate a response using Ollama.
    """

    llm = get_llm()

    response = llm.invoke(message)

    return response.content