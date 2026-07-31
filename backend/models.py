# models.py
import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship

from database import Base

class User(Base):
    """
    Admin Users authorized to access the Admin Dashboard.
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="admin", nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)


class Call(Base):
    """
    Represents an incoming phone call session.
    """
    __tablename__ = "calls"

    id = Column(String, primary_key=True, index=True)  # Twilio Call SID or custom UUID
    caller_number = Column(String, nullable=False)
    start_time = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
    end_time = Column(DateTime, nullable=True)
    duration = Column(Integer, nullable=True)  # In seconds
    status = Column(String, default="missed", nullable=False)  # 'completed', 'transferred', 'missed'
    transferred_to = Column(String, nullable=True)  # Department name or phone number if status is 'transferred'

    transcripts = relationship("Transcript", back_populates="call", cascade="all, delete-orphan")


class Transcript(Base):
    """
    Represents individual turns inside a call conversation transcript.
    """
    __tablename__ = "transcripts"

    id = Column(Integer, primary_key=True, index=True)
    call_id = Column(String, ForeignKey("calls.id"), nullable=False)
    speaker = Column(String, nullable=False)  # 'user', 'assistant', 'system'
    text = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    call = relationship("Call", back_populates="transcripts")


class Department(Base):
    """
    College departments mapped to phone extensions/numbers for forwarding.
    """
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    phone_number = Column(String, nullable=False)


class Document(Base):
    """
    Official college documents uploaded to the RAG knowledge base.
    """
    __tablename__ = "documents"

    id = Column(String, primary_key=True, index=True)  # UUID hex or stored file identifier
    filename = Column(String, nullable=False)  # Original friendly name (e.g. 'admissions.pdf')
    stored_name = Column(String, unique=True, nullable=False)  # Stored filename (with UUID prefix)
    chunks_count = Column(Integer, nullable=False)
    upload_date = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)
