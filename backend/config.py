# config.py
import os
from dotenv import load_dotenv

# Load environmental variables from .env file
load_dotenv()

# Database
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:%40Reddy01@localhost:5432/ai_voice_receptionist")
DB_FALLBACK = os.getenv("DB_FALLBACK", "False").lower() in ("true", "1", "yes")

# Security
JWT_SECRET = os.getenv("JWT_SECRET", "super_secret_security_key_for_jwt_tokens_2026")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

# Uploads
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")

# Chroma DB
CHROMA_DIR = os.getenv("CHROMA_DIR", "chroma_db")
CHROMA_COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "documents")

# Frontend
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")

# Ollama
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")

# Embeddings
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

# Retriever
RETRIEVER_TOP_K = int(os.getenv("RETRIEVER_TOP_K", "5"))

# Text Splitter
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))

# STT / TTS API Keys & Providers
STT_PROVIDER = os.getenv("STT_PROVIDER", "web_speech")
DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY", "")

TTS_PROVIDER = os.getenv("TTS_PROVIDER", "browser")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Telephony
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "")