# config.py

# Uploads
UPLOAD_DIR = "uploads"

# Chroma DB
CHROMA_DIR = "chroma_db"
CHROMA_COLLECTION_NAME = "documents"

# Frontend
FRONTEND_ORIGIN = "http://localhost:5173"

# Ollama
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "llama3"

# Embeddings
OLLAMA_EMBED_MODEL = "nomic-embed-text"

# Retriever
RETRIEVER_TOP_K = 5

# Text Splitter
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200