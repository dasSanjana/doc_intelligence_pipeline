import os
from pathlib import Path
import random
import time
from typing import Type
from pydantic import BaseModel

from config import GEMINI_MODEL, MODEL_NAME, MODEL_OPTIONS

# Primary model first, followed by stable GA fallbacks if 503/429 occurs
GEMINI_FALLBACK_MODELS = [
    GEMINI_MODEL,
    "gemini-3.5-flash",
]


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


def _call_gemini_with_fallback(api_key: str, contents, config) -> str:
    """Retries transient 503/429 spikes with jitter and falls back across Gemini 3.5 models."""
    from google import genai
    from google.genai.errors import APIError

    client = genai.Client(api_key=api_key)
    last_err: Exception | None = None

    for model_name in dict.fromkeys(GEMINI_FALLBACK_MODELS):
        for attempt in range(4):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=config,
                )
                return (response.text or "").strip()
            except APIError as e:
                last_err = e
                if e.code == 404:
                    # Model unavailable for this key; skip straight to next fallback model
                    break
                if e.code in (429, 500, 502, 503, 504):
                    time.sleep((2 ** attempt) + random.uniform(0.3, 1.2))
                    continue
                raise

    raise RuntimeError(f"All Gemini models unavailable after retries: {last_err}")

def transcribe_image(image_source: Path | bytes, prompt: str) -> str:
    """Runs OCR transcription using Gemini API (if key is set) or local Ollama."""
    api_key = _get_gemini_key()
    if api_key:
        from google.genai import types

        img_bytes = (
            Path(image_source).read_bytes()
            if isinstance(image_source, (str, Path))
            else image_source
        )
        return _call_gemini_with_fallback(
            api_key=api_key,
            contents=[
                types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                prompt,
            ],
            config=types.GenerateContentConfig(temperature=0.1),
        )

    from ollama import chat

    response = chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt, "images": [image_source]}],
        options=MODEL_OPTIONS,
    )
    return response.message.content.strip()


def generate_structured_json(prompt: str, schema: Type[BaseModel]) -> str:
    """Generates schema-validated JSON string using Gemini API or local Ollama."""
    api_key = _get_gemini_key()
    if api_key:
        from google.genai import types

        return _call_gemini_with_fallback(
            api_key=api_key,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.1,
                response_mime_type="application/json",
                response_schema=schema,
            ),
        )

    from ollama import chat

    response = chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        format=schema.model_json_schema(),
        options=MODEL_OPTIONS,
    )
    return response.message.content.strip()