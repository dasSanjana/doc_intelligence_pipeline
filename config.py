from ollama import ChatResponse
from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv()

def _get_gemini_key() -> str | None:
    key = os.getenv("GEMINI_API_KEY")
    if key:
        return key
    try:
        import streamlit as st
        return st.secrets.get("GEMINI_API_KEY")
    except Exception:
        return None

GEMINI_API_KEY = _get_gemini_key()
PROVIDER = "gemini" if GEMINI_API_KEY else "ollama"

# Local Ollama settings
MODEL_NAME = "qwen2.5vl:7b"
OLLAMA_URL = "http://localhost:11434"
MODEL_OPTIONS = {
    "temperature": 0.1,
    "num_ctx": 8192,
}

# Cloud Gemini settings (used automatically on Streamlit Cloud)
GEMINI_MODEL = "gemini-3.5-flash-lite"

MODEL_NAME = 'qwen2.5vl:7b'
OLLAMA_URL = 'http://localhost:11434'
VISION_EXTENSIONS = {".jpeg", ".jpg", ".png", ".webp"}
TEXT_EXTENSIONS = {".doc", ".docx", ".txt", ".pdf"}
SUPPORTED_FILES = VISION_EXTENSIONS | TEXT_EXTENSIONS
MAX_FILE_SIZE = 50 
MAX_PDF_PAGES = 100 
IMG_RES = 180 
TIMEOUT = 60 
MODEL_OPTIONS = {
    "temperature": 0.1,
    "num_ctx": 8192,  # Prevents context truncation on dense multi-page extractions
}
OUTPUT = Path('/Users/sanjanadas/projects/document_pipeline/data_out')