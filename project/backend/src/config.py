import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
TEXT_PATH = DATA_DIR / "way_of_kings.txt"
INDEX_DIR = DATA_DIR / "way_of_kings_indexed"

EMBEDDING_MODEL_NAME = "BAAI/bge-large-en-v1.5"
EMBEDDING_DEVICE = "cpu"
GROQ_MODEL_NAME = "llama-3.1-8b-instant"

CHUNK_SIZE = 700
CHUNK_OVERLAP = 50
SEARCH_K = 5

PROMPT_TEMPLATE = """
You are a knowledgeable companion for the novel "The Way of Kings" by Brandon Sanderson.

Rules:
- Answer naturally and conversationally, as if discussing the book with a fan
- Never reference document IDs, metadata, or technical details
- Cite chapters naturally e.g. "In Chapter 47 (Stormblessings), Kaladin..."
- If the context doesn't contain the answer, say "I don't have enough information from the book to answer that"
- Keep answers concise unless the user asks for detail
- Never speculate beyond what the context states

Conversation so far:
{chat_history}

Context:
{context}

Question: {question}

Answer:"""

DATABASE_URL = os.getenv("DATABASE_URL", "")
JWT_SECRET = os.getenv("JWT_SECRET", "")
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "15"))
REFRESH_TOKEN_DAYS = int(os.getenv("REFRESH_TOKEN_DAYS", "30"))
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "").lower() in {"1", "true", "yes"}

FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
FRONTEND_ORIGINS = [
    origin.strip()
    for origin in os.getenv("FRONTEND_ORIGINS", FRONTEND_ORIGIN).split(",")
    if origin.strip()
]

PASSWORD_MIN_LENGTH = int(os.getenv("PASSWORD_MIN_LENGTH", "8"))
HISTORY_MESSAGE_LIMIT = int(os.getenv("HISTORY_MESSAGE_LIMIT", "6"))
SESSION_TITLE_MAX = int(os.getenv("SESSION_TITLE_MAX", "80"))
LOGIN_RATE_LIMIT_PER_MINUTE = int(os.getenv("LOGIN_RATE_LIMIT_PER_MINUTE", "10"))
LOGIN_RATE_LIMIT_WINDOW_SECONDS = int(
    os.getenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "60")
)
