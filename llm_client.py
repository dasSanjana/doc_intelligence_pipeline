from pathlib import Path
from typing import Type
from pydantic import BaseModel

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    MODEL_NAME,
    MODEL_OPTIONS,
    PROVIDER,
)
import os
from pathlib import Path
from typing import Type
from pydantic import BaseModel



def _get_gemini_key() -> str | None:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if key:
        return key
    try:
        import streamlit as st
        secret_key = st.secrets.get("GEMINI_API_KEY", "")
        if secret_key and str(secret_key).strip():
            return str(secret_key).strip()
    except Exception:
        pass
    return None

def transcribe_image(image_source: Path | bytes, prompt: str) -> str:
    """Runs OCR transcription using either Gemini API (if key is set) or local Ollama."""
    api_key = _get_gemini_key()
    if api_key:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        img_bytes = (
            Path(image_source).read_bytes()
            if isinstance(image_source, (str, Path))
            else image_source
        )
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                prompt,
            ],
            config=types.GenerateContentConfig(temperature=0.1),
        )
        return (response.text or "").strip()

    from ollama import chat

    response = chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt, "images": [image_source]}],
        options=MODEL_OPTIONS,
    )
    return response.message.content.strip()

def generate_structured_json(prompt: str, schema: Type[BaseModel]) -> str:
    """Generates schema-validated JSON string using either Ollama or Gemini API."""
    if PROVIDER == "gemini":
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.1,
                response_mime_type="application/json",
                response_schema=schema,
            ),
        )
        return (response.text or "").strip()

    from ollama import chat

    response = chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        format=schema.model_json_schema(),
        options=MODEL_OPTIONS,
    )
    return response.message.content.strip()