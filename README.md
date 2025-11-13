# Jira AutoTicket Creator

Minimal, Jira-styled web app that turns a plain-text description into **Jira tickets** using a **local Ollama model**
(e.g., `codellama:7b-instruct`) and creates them in Jira Cloud.

## Quick Start

```bash
# 0) Ensure Ollama is installed and running
ollama serve
ollama pull codellama:7b-instruct

# 1) Create a virtual environment (recommended) or install system-wide
python3 -m venv .venv && source .venv/bin/activate

# 2) Install Python dependencies
pip install -r requirements.txt

# 3) Run the FastAPI server
uvicorn app.main:app --reload

# 4) Open the UI
open http://localhost:8000/ui
```

## Configure

Edit `.env` to match your Jira Cloud and local model settings.

**Important**: Treat your `JIRA_API_TOKEN` like a password. Rotate if it was shared.

## How it works

1. Frontend sends your description and project key to `/api/parse`.
2. `app/ai.py` asks your local model to produce normalized JSON tickets.
3. Frontend immediately posts those tickets to `/api/create`.
4. `app/jira.py` creates an Epic first (if present), then bulk creates the rest.
5. Results show as clickable Jira keys.
