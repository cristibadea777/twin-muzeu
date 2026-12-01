# config.py — Configurare LLM pentru proiectul TwinMuzeul
# MODIFICAȚI această linie pentru a schimba provider-ul:

LLM_PROVIDER = "groq"  # schimbați cu "ollama" pentru rulare locală offline

# ─── Nu modificați mai jos această linie ───────────────────────────────────────

import os
from dotenv import load_dotenv

load_dotenv()

if LLM_PROVIDER == "groq":
    from groq import Groq
    client = Groq(api_key=os.environ.get("GROQ_API_KEY", ""))
    MODEL_TEXT = "openai/gpt-oss-120b"
    MODEL_VISION = "llama-3.2-11b-vision-preview"
    BASE_URL = None
elif LLM_PROVIDER == "ollama":
    from openai import OpenAI # instalează cu pip install openai sau uv add openai
    client = OpenAI(api_key="ollama", base_url="http://localhost:11434/v1")
    MODEL_TEXT = "llama3.2:3b"
    MODEL_VISION = "llava:7b"
    BASE_URL = "http://localhost:11434/v1"
    
else:
    raise ValueError(f"LLM_PROVIDER necunoscut: '{LLM_PROVIDER}'. Folosiți 'groq' sau 'ollama'.")

def llm(prompt: str, system: str = "Ești un asistent expert în patrimoniu cultural. Răspunzi în română.",
         temperature: float = 0.2, max_tokens: int = 1024) -> str:
    """Helper simplu pentru apel LLM — folosit în toți agenții."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    resp = client.chat.completions.create(
        model=MODEL_TEXT,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens
    )
    return resp.choices[0].message.content
