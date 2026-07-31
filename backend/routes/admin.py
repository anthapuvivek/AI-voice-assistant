# routes/admin.py
import datetime
import logging
import hashlib
import os
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, Field
from sqlalchemy import func, desc
from sqlalchemy.orm import Session
from jose import JWTError, jwt

from config import JWT_SECRET, JWT_ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
from database import get_db
from models import User, Call, Transcript, Department, Document

logger = logging.getLogger("routes.admin")
router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/upload") # fallbacks

# --- Pydantic Schemas ---
class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class DepartmentBase(BaseModel):
    name: str = Field(..., min_length=2)
    phone_number: str = Field(..., min_length=7)

class DepartmentResponse(DepartmentBase):
    id: int
    class Config:
        from_attributes = True

# --- Auth Helpers ---
def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        salt_hex, hash_hex = hashed_password.split('$')
        salt = bytes.fromhex(salt_hex)
        hash_bytes = hashlib.pbkdf2_hmac('sha256', plain_password.encode('utf-8'), salt, 100000)
        return hash_bytes.hex() == hash_hex
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    salt = os.urandom(16)
    hash_bytes = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return f"{salt.hex()}${hash_bytes.hex()}"

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.datetime.utcnow() + datetime.timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

def get_current_admin(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise credentials_exception
    return user

# --- Auth Routes ---
@router.post("/register", response_model=Token)
def register_admin(payload: UserRegister, db: Session = Depends(get_db)):
    """
    POST /admin/register
    Creates a new admin user if username is unique. Returns access token.
    """
    existing_user = db.query(User).filter(User.username == payload.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")

    hashed_pw = get_password_hash(payload.password)
    user = User(username=payload.username, hashed_password=hashed_pw, role="admin")
    db.add(user)
    db.commit()

    token = create_access_token(data={"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}

@router.post("/login", response_model=Token)
def login_admin(payload: UserLogin, db: Session = Depends(get_db)):
    """
    POST /admin/login
    Authenticates username and password. Returns access token.
    """
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    token = create_access_token(data={"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}

@router.get("/me")
def get_me(admin: User = Depends(get_current_admin)):
    """
    GET /admin/me
    Returns current authenticated admin information.
    """
    return {"username": admin.username, "role": admin.role, "created_at": admin.created_at.isoformat()}


# --- Call History & Transcripts ---
@router.get("/calls")
def list_calls(
    status_filter: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin)
):
    """
    GET /admin/calls
    Lists historical phone logs. Optional filters by call status.
    """
    query = db.query(Call)
    if status_filter:
        query = query.filter(Call.status == status_filter)
    
    calls = query.order_by(desc(Call.start_time)).limit(limit).all()
    return [
        {
            "id": c.id,
            "caller_number": c.caller_number,
            "start_time": c.start_time.isoformat(),
            "end_time": c.end_time.isoformat() if c.end_time else None,
            "duration": c.duration,
            "status": c.status,
            "transferred_to": c.transferred_to
        }
        for c in calls
    ]

@router.get("/calls/{call_id}/transcript")
def get_call_transcript(
    call_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin)
):
    """
    GET /admin/calls/{call_id}/transcript
    Returns chronological message turns for the given call log.
    """
    transcripts = (
        db.query(Transcript)
        .filter(Transcript.call_id == call_id)
        .order_by(Transcript.timestamp.asc())
        .all()
    )
    return [
        {
            "speaker": t.speaker,
            "text": t.text,
            "timestamp": t.timestamp.isoformat()
        }
        for t in transcripts
    ]


# --- Analytics Aggregations ---
@router.get("/analytics")
def get_analytics(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    """
    GET /admin/analytics
    Calculates aggregated metrics for calls, statuses, durations, and popular departments.
    """
    # 1. Total volumes
    total_calls = db.query(Call).count()
    if total_calls == 0:
        return {
            "total_calls": 0,
            "average_duration": 0,
            "status_distribution": {},
            "popular_departments": {},
            "daily_volume": {},
            "top_questions": []
        }

    # 2. Average Duration (for calls that have duration populated)
    avg_dur = db.query(func.avg(Call.duration)).filter(Call.duration != None).scalar() or 0.0

    # 3. Status Distribution
    status_counts = db.query(Call.status, func.count(Call.id)).group_by(Call.status).all()
    status_dist = {status_name: count for status_name, count in status_counts}

    # 4. Popular Departments
    dept_counts = (
        db.query(Call.transferred_to, func.count(Call.id))
        .filter(Call.transferred_to != None)
        .group_by(Call.transferred_to)
        .all()
    )
    popular_depts = {dept_name: count for dept_name, count in dept_counts}

    # 5. Daily call volumes (last 30 days)
    daily_counts = (
        db.query(func.date(Call.start_time).label("date"), func.count(Call.id))
        .group_by(func.date(Call.start_time))
        .order_by("date")
        .limit(30)
        .all()
    )
    daily_volume = {str(row[0]): row[1] for row in daily_counts}

    # 6. Top/Common Questions (frequency of user transcript queries)
    # Group similar transcripts together
    top_queries = (
        db.query(Transcript.text, func.count(Transcript.id).label("freq"))
        .filter(Transcript.speaker == "user")
        .group_by(Transcript.text)
        .order_by(desc("freq"))
        .limit(10)
        .all()
    )
    top_questions = [{"text": q[0], "frequency": q[1]} for q in top_queries]

    return {
        "total_calls": total_calls,
        "average_duration": round(float(avg_dur), 2),
        "status_distribution": status_dist,
        "popular_departments": popular_depts,
        "daily_volume": daily_volume,
        "top_questions": top_questions
    }


# --- Department Forwarding Configurations ---
@router.get("/departments", response_model=List[DepartmentResponse])
def list_departments(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    """
    GET /admin/departments
    Lists all college departments and extension numbers.
    """
    return db.query(Department).order_by(Department.name).all()

@router.post("/departments", response_model=DepartmentResponse)
def add_department(payload: DepartmentBase, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    """
    POST /admin/departments
    Creates a new department mapping record.
    """
    existing = db.query(Department).filter(Department.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Department already registered")
        
    dept = Department(name=payload.name, phone_number=payload.phone_number)
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return dept

@router.put("/departments/{id}", response_model=DepartmentResponse)
def update_department(
    id: int, 
    payload: DepartmentBase, 
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin)
):
    """
    PUT /admin/departments/{id}
    Updates an existing department's name or target number.
    """
    dept = db.query(Department).filter(Department.id == id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department mapping not found")

    dept.name = payload.name
    dept.phone_number = payload.phone_number
    db.commit()
    db.refresh(dept)
    return dept

@router.delete("/departments/{id}")
def delete_department(id: int, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    """
    DELETE /admin/departments/{id}
    Removes a department forwarding record.
    """
    dept = db.query(Department).filter(Department.id == id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department mapping not found")

    db.delete(dept)
    db.commit()
    return {"status": "success", "message": "Department forwarded mapping deleted successfully"}
