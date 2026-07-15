"""
config.py
Loads environment variables once, shared across all agents.
"""
import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant").strip()
GMAIL_ENABLED = os.getenv("GMAIL_ENABLED", "false").strip().lower() == "true"
FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-key-change-me")
PORT = int(os.getenv("PORT", "5000"))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

TASKS_FILE = os.path.join(DATA_DIR, "tasks.json")
LOG_FILE = os.path.join(DATA_DIR, "activity_log.json")
GMAIL_TOKEN_FILE = os.path.join(BASE_DIR, "token.json")
GMAIL_CREDENTIALS_FILE = os.path.join(BASE_DIR, "credentials.json")
