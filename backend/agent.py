# agent.py
import logging
from sqlalchemy.orm import Session
from typing import Dict, Tuple

from config import OLLAMA_MODEL, RETRIEVER_TOP_K
from models import Call, Transcript, Department
from llm import get_llm
from rag.retriever import get_retriever

logger = logging.getLogger("agent")

# --- Keywords for Guardrails ---
ABUSIVE_KEYWORDS = {
    "fuck", "shit", "bitch", "asshole", "bastard", "cunt", "motherfucker", 
    "dick", "whore", "ass", "idiot", "garbage", "trash", "stupid"
}

EMERGENCY_KEYWORDS = {
    "fire", "shooter", "active shooter", "weapon", "bomb", "medical emergency",
    "heart attack", "choking", "bleeding", "unconscious", "accident", "police", 
    "ambulance", "security threat", "hostage"
}

# --- Prompt Templates ---
CLASSIFY_PROMPT = """You are a classification system. Analyze the user's input query.
Determine if the query is related to college admissions, fee structures, courses, programs, syllabus, transport, hostel, campus facilities, faculty, calendar, rules, departments, or other college-related matters.
Answer with exactly 'COLLEGE' if it is college-related.
Answer with exactly 'OUT_OF_SCOPE' if it is unrelated (e.g. politics, medical advice, personal finance advice, stock market, sports, general knowledge trivia).

Query: "{query}"
Category:"""

AGENT_RESPONSE_PROMPT = """You are the official AI Voice Receptionist for our college. Welcome callers politely.
Answer the question using ONLY the context provided below.
Do NOT make things up or use general knowledge if the context doesn't mention it.
Speak in natural, concise sentences (1-3 sentences max) since your response will be read aloud over the phone.

Context:
{context}

Previous Conversation History:
{history}

Caller: {question}
Receptionist:"""

def check_abuse(text: str) -> bool:
    """Checks if user input contains abusive language."""
    words = text.lower().split()
    for w in words:
        # Strip punctuation
        w_cleaned = "".join(c for c in w if c.isalnum())
        if w_cleaned in ABUSIVE_KEYWORDS:
            return True
    return False

def check_emergency(text: str) -> bool:
    """Checks if user input signals an emergency."""
    text_lower = text.lower()
    for k in EMERGENCY_KEYWORDS:
        if k in text_lower:
            return True
    return False

def is_college_related(query: str) -> bool:
    """
    Uses the LLM to classify if a query is college-related or out of scope.
    """
    llm = get_llm()
    prompt = CLASSIFY_PROMPT.format(query=query)
    try:
        response = llm.invoke(prompt)
        category = response.content.strip().upper()
        logger.info(f"Query classification for '{query}': {category}")
        return "COLLEGE" in category
    except Exception as exc:
        logger.error(f"Classification failed, defaulting to college-related. Error: {exc}")
        return True

def get_conversation_history(db: Session, call_id: str, limit: int = 5) -> str:
    """
    Fetches recent conversation turns for the call_id and formats them as string.
    """
    turns = (
        db.query(Transcript)
        .filter(Transcript.call_id == call_id)
        .order_by(Transcript.timestamp.desc())
        .limit(limit)
        .all()
    )
    # Reverse so they are chronological
    turns.reverse()
    
    formatted_turns = []
    for turn in turns:
        if turn.speaker == "user":
            formatted_turns.append(f"Caller: {turn.text}")
        elif turn.speaker == "assistant":
            formatted_turns.append(f"Receptionist: {turn.text}")
    
    return "\n".join(formatted_turns)

def run_agent_turn(db: Session, call_id: str, caller_number: str, message: str) -> Dict[str, str]:
    """
    Runs one full turn of the agent receptionist.
    Evaluates:
      1. Database state initialization
      2. Abuse guardrails
      3. Emergency forwarding
      4. Scope validation (redirect out-of-scope)
      5. RAG Retrieval & Prompting
      6. Action extraction (Transfers / Disconnects)
    
    Returns a dict: {"answer": str, "action": str, "target": str}
      actions: 'none', 'transfer', 'disconnect'
    """
    logger.info(f"Processing turn for Call={call_id} | Msg='{message}'")

    # 1. Fetch or create Call record in DB
    call = db.query(Call).filter(Call.id == call_id).first()
    if not call:
        call = Call(id=call_id, caller_number=caller_number, status="in-progress")
        db.add(call)
        db.commit()

    # 2. Check Abusive Language
    if check_abuse(message):
        # Count previous user turn warnings or abuse in transcripts
        prior_warnings = (
            db.query(Transcript)
            .filter(Transcript.call_id == call_id, Transcript.speaker == "system", Transcript.text.contains("abuse-warning"))
            .count()
        )

        if prior_warnings >= 1:
            # End call
            answer = "Due to continued use of inappropriate language, I am ending this call. Goodbye."
            call.status = "completed"
            db.commit()
            
            # Save transcripts
            db.add(Transcript(call_id=call_id, speaker="user", text=message))
            db.add(Transcript(call_id=call_id, speaker="assistant", text=answer))
            db.add(Transcript(call_id=call_id, speaker="system", text="abuse-disconnect"))
            db.commit()
            
            return {"answer": answer, "action": "disconnect", "target": ""}
        else:
            # Warn user
            answer = "Please remain polite. I am here to help you with college inquiries. If the use of offensive language continues, I will have to end this call."
            
            # Save transcripts
            db.add(Transcript(call_id=call_id, speaker="user", text=message))
            db.add(Transcript(call_id=call_id, speaker="assistant", text=answer))
            db.add(Transcript(call_id=call_id, speaker="system", text="abuse-warning"))
            db.commit()
            
            return {"answer": answer, "action": "none", "target": ""}

    # 3. Check Emergency Keywords
    if check_emergency(message):
        answer = "I am transferring your call to Campus Security and Emergency Services immediately. Please hold."
        call.status = "transferred"
        call.transferred_to = "Security"
        db.commit()

        # Save transcripts
        db.add(Transcript(call_id=call_id, speaker="user", text=message))
        db.add(Transcript(call_id=call_id, speaker="assistant", text=answer))
        db.add(Transcript(call_id=call_id, speaker="system", text="emergency-transfer"))
        db.commit()

        # Fetch Emergency number from DB mapping if present, default to '911' or campus emergency
        dept = db.query(Department).filter(Department.name.like("%Security%")).first()
        transfer_target = dept.phone_number if dept else "+15550199" # Default emergency stub

        return {"answer": answer, "action": "transfer", "target": transfer_target}

    # 4. Save User input transcript turn
    db.add(Transcript(call_id=call_id, speaker="user", text=message))
    db.commit()

    # 5. Check scope validation (college questions only)
    if not is_college_related(message):
        answer = "I am only programmed to answer questions about the college and its admissions. Please let me know if you have questions regarding admissions, fees, hostel, or departments."
        
        # Save transcript turn
        db.add(Transcript(call_id=call_id, speaker="assistant", text=answer))
        db.commit()
        return {"answer": answer, "action": "none", "target": ""}

    # 6. RAG Retrieval & Prompt Execution
    retriever = get_retriever()
    try:
        relevant_docs = retriever.invoke(message)
    except Exception as exc:
        logger.error(f"Retriever search failed: {exc}")
        relevant_docs = []

    if not relevant_docs:
        # Fallback if no relevant docs: offer transfer to general admissions
        answer = "I couldn't find details about that in my documents. Let me transfer you to the Admissions Office so a representative can help you."
        call.status = "transferred"
        call.transferred_to = "Admissions Office"
        db.commit()

        db.add(Transcript(call_id=call_id, speaker="assistant", text=answer))
        db.commit()

        dept = db.query(Department).filter(Department.name.like("%Admissions%")).first()
        transfer_target = dept.phone_number if dept else "+15550100" # Default admissions stub

        return {"answer": answer, "action": "transfer", "target": transfer_target}

    context = "\n\n".join(doc.page_content for doc in relevant_docs)
    history = get_conversation_history(db, call_id, limit=4)

    prompt = AGENT_RESPONSE_PROMPT.format(
        context=context,
        history=history,
        question=message
    )

    llm = get_llm()
    try:
        response = llm.invoke(prompt)
        answer = response.content.strip()
    except Exception as exc:
        logger.exception("LLM generation failed")
        answer = "I apologize, I am experiencing technical issues. Let me transfer you to the Main Office."
        call.status = "transferred"
        call.transferred_to = "Administration"
        db.commit()
        db.add(Transcript(call_id=call_id, speaker="assistant", text=answer))
        db.commit()
        
        dept = db.query(Department).filter(Department.name.like("%Administration%")).first()
        transfer_target = dept.phone_number if dept else "+15550111"
        return {"answer": answer, "action": "transfer", "target": transfer_target}

    # Clean up standard empty/hallucinatory failures
    if "don't know" in answer.lower() or "cannot answer" in answer.lower() or "context does not" in answer.lower() or len(answer) < 5:
        # Transfer if LLM is unable to answer from context
        answer = "I'm sorry, I don't have that specific information in my records. Let me transfer you to the Admissions Office for further assistance."
        call.status = "transferred"
        call.transferred_to = "Admissions Office"
        db.commit()
        db.add(Transcript(call_id=call_id, speaker="assistant", text=answer))
        db.commit()

        dept = db.query(Department).filter(Department.name.like("%Admissions%")).first()
        transfer_target = dept.phone_number if dept else "+15550100"
        return {"answer": answer, "action": "transfer", "target": transfer_target}

    # Save Assistant Turn
    db.add(Transcript(call_id=call_id, speaker="assistant", text=answer))
    call.status = "completed"  # Standard turn assumes completion of caller task unless transferred later
    db.commit()

    return {"answer": answer, "action": "none", "target": ""}
