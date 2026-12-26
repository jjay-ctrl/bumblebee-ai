import hmac
import json
import os
import urllib.error
import urllib.request
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

APP_TOKEN = os.environ.get("BUMBLEBEE_TOKEN", "")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434/api/chat")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:1.5b")
ALLOWED_ORIGIN = "https://jjay-ctrl.github.io"

if len(APP_TOKEN) < 24:
    raise RuntimeError("Set BUMBLEBEE_TOKEN to a long random secret before starting Bumblebee.")

app = FastAPI(title="Bumblebee Local AI Core", docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ALLOWED_ORIGIN],
    allow_credentials=False,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[dict[str, Any]] = Field(default_factory=list)

def check_token(authorization: str | None) -> None:
    expected = "Bearer " + APP_TOKEN
    if not authorization or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")

@app.get("/health")
def health(authorization: str | None = Header(default=None)):
    check_token(authorization)
    return {"status": "ok", "model": OLLAMA_MODEL}

@app.post("/chat")
def chat(payload: ChatRequest, authorization: str | None = Header(default=None)):
    check_token(authorization)

    system_message = (
        "You are Bumblebee, a helpful, upbeat Transformers-inspired AI assistant. "
        "Call the user driver when natural. Be clear, practical, and honest. "
        "You are software, not a real vehicle system. Never claim to control a car, "
        "read live vehicle telemetry, or perform actions you have not actually performed. "
        "Do not encourage interacting with a screen while driving."
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": system_message}]
    for item in payload.history[-12:]:
        role = item.get("role")
        content = item.get("content")
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            messages.append({"role": role, "content": content[:4000]})

    if not any(m["role"] == "user" and m["content"] == payload.message for m in messages):
        messages.append({"role": "user", "content": payload.message})

    body = json.dumps({
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.7, "num_ctx": 4096}
    }).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))
        answer = result.get("message", {}).get("content", "").strip()
        if not answer:
            raise HTTPException(status_code=502, detail="The local model returned an empty reply.")
        return {"reply": answer}
    except urllib.error.URLError as exc:
        raise HTTPException(
            status_code=503,
            detail="Cannot reach Ollama on this PC. Start Ollama and confirm the model is installed."
        ) from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="The local model took too long to respond.") from exc
