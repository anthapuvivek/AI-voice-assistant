# tests/test_agent.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base
from models import Call, Transcript, Department, Document
from agent import (
    check_abuse,
    check_emergency,
    is_college_related,
    run_agent_turn,
)

# Set up an in-memory SQLite database for testing
TEST_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db_session():
    # Create tables
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        # Drop tables
        Base.metadata.drop_all(bind=engine)


def test_check_abuse():
    assert check_abuse("Hello there") is False
    assert check_abuse("You are an idiot assistant") is True
    assert check_abuse("This is complete garbage") is True
    assert check_abuse("What a stupid system") is True


def test_check_emergency():
    assert check_emergency("What are the fees?") is False
    assert check_emergency("There is a fire in the hostel!") is True
    assert check_emergency("Someone is bleeding out, call an ambulance") is True
    assert check_emergency("active shooter reported on campus") is True


def test_abuse_escalation(db_session):
    call_id = "test_call_1"
    caller = "+15559999"
    
    # Turn 1: User is abusive -> should get a warning
    res1 = run_agent_turn(db_session, call_id, caller, "Shut up, you idiot!")
    assert "please remain polite" in res1["answer"].lower()
    assert res1["action"] == "none"
    
    # Turn 2: User is abusive again -> should trigger disconnect
    res2 = run_agent_turn(db_session, call_id, caller, "You are useless, shit head!")
    assert "ending this call" in res2["answer"].lower()
    assert res2["action"] == "disconnect"
    
    # Check DB logs
    warnings_count = db_session.query(Transcript).filter(
        Transcript.call_id == call_id, 
        Transcript.speaker == "system", 
        Transcript.text == "abuse-warning"
    ).count()
    disconnects_count = db_session.query(Transcript).filter(
        Transcript.call_id == call_id, 
        Transcript.speaker == "system", 
        Transcript.text == "abuse-disconnect"
    ).count()
    
    assert warnings_count == 1
    assert disconnects_count == 1


def test_emergency_transfer(db_session):
    call_id = "test_call_2"
    caller = "+15559999"
    
    # Register a security department in DB
    sec_dept = Department(name="Campus Security", phone_number="+15550199")
    db_session.add(sec_dept)
    db_session.commit()
    
    res = run_agent_turn(db_session, call_id, caller, "Help, there is a fire in the library!")
    assert "transferring" in res["answer"].lower()
    assert res["action"] == "transfer"
    assert res["target"] == "+15550199"
    
    # Check Call status in DB
    call = db_session.query(Call).filter(Call.id == call_id).first()
    assert call.status == "transferred"
    assert call.transferred_to == "Security"
