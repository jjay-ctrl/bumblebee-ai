# Bumblebee Local AI Core

This backend runs Ollama on your Windows PC and exposes only an authenticated /chat endpoint.
The GitHub Pages frontend sends a Bearer token; keep that token private.

## Requirements
- Windows 10
- Ollama installed and running
- Python 3.11 or newer
- A local Ollama model (default: qwen2.5:1.5b)

## Run in PowerShell from this folder
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
$env:BUMBLEBEE_TOKEN = "PASTE_THE_RANDOM_TOKEN_YOU_GENERATED_LOCALLY"
$env:OLLAMA_MODEL = "qwen2.5:1.5b"
py -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Do not commit your token or put it in this repository. Keep the terminal window open while using Bumblebee.
