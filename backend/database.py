# database.py
import logging
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from config import DATABASE_URL, DB_FALLBACK

logger = logging.getLogger("database")

# Handle PostgreSQL vs SQLite connect args
connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

try:
    if DATABASE_URL.startswith("sqlite"):
        engine = create_engine(DATABASE_URL, connect_args=connect_args)
    else:
        # Try establishing connection to primary DB (PostgreSQL)
        engine = create_engine(
            DATABASE_URL,
            pool_size=20,
            max_overflow=10,
            pool_recycle=3600,
            connect_args=connect_args
        )
        # Verify connection works
        with engine.connect() as conn:
            pass
        logger.info("Successfully connected to primary database.")
except Exception as exc:
    if not DB_FALLBACK:
        logger.error(f"Primary database connection failed: {exc}")
        raise exc
    logger.warning(f"Primary database connection failed: {exc}")
    logger.warning("Falling back to local SQLite database: sqlite:///./receptionist_fallback.db")
    DATABASE_URL = "sqlite:///./receptionist_fallback.db"
    connect_args = {"check_same_thread": False}
    engine = create_engine(DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    """
    Dependency that yields a database session.
    Closes the session after the request life-cycle.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """
    Creates database tables if they do not exist.
    """
    logger.info("Initializing database tables...")
    from models import User, Call, Transcript, Department, Document
    Base.metadata.create_all(bind=engine)
    
    # Seed default admin user (username='admin', password='admin123') if empty
    db = SessionLocal()
    try:
        from models import User
        if db.query(User).count() == 0:
            logger.info("No admin accounts found. Seeding default admin user...")
            import hashlib
            import os
            salt = os.urandom(16)
            hash_bytes = hashlib.pbkdf2_hmac('sha256', b"admin123", salt, 100000)
            hashed_pw = f"{salt.hex()}${hash_bytes.hex()}"
            default_admin = User(username="admin", hashed_password=hashed_pw, role="admin")
            db.add(default_admin)
            db.commit()
            logger.info("Default admin account seeded successfully: admin / admin123")
    except Exception as exc:
        logger.warning(f"Could not seed default admin user: {exc}")
    finally:
        db.close()
