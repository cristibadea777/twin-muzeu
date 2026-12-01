@echo off & cd /d "%~dp0" & uv run python -x "%~f0" & pause & exit /b
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

resp = client.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[
        {"role": "user", "content": "Salut! Spune: Cuvant random: un cuvant random."}
    ],
)

print("Groq functioneaza:", resp.choices[0].message.content)