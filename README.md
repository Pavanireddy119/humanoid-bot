# AI Banking Engagement Bot with RAG

Enterprise-style AI banking assistant built with plain HTML/CSS/JavaScript, FastAPI, SQLite, LangGraph, OpenRouter, and a RAG knowledge layer.

## Features

- User activity tracking for page visits, clicks, scrolling, time spent, exit intent, and abandoned forms
- Humanoid popup assistant that appears based on customer behavior
- Banking chatbot with typing animation and persistent browser chat history
- SQLite persistence for `users`, `activity_logs`, `chats`, and `recommendations`
- LangGraph workflow with Behavior, Intent, RAG Retrieval, Recommendation, and Response agents
- RAG over banking documents in `documents/` with ChromaDB when installed and lexical fallback
- Product flows for loans, credit cards, investments, support FAQs, fraud help, and form recovery
- OpenRouter model aliases for GPT, Claude, DeepSeek, and Llama

## Project Structure

```text
bank-ai-bot/
|-- backend/
|   |-- main.py
|   |-- database.py
|   |-- rag.py
|   |-- langgraph_flow.py
|   |-- openrouter_client.py
|   |-- models.py
|   |-- requirements.txt
|   `-- agents/
|       |-- behavior_agent.py
|       |-- intent_agent.py
|       |-- rag_agent.py
|       |-- recommendation_agent.py
|       `-- response_agent.py
|-- frontend/
|   |-- index.html
|   |-- loans.html
|   |-- cards.html
|   |-- investments.html
|   |-- style.css
|   `-- script.js
|-- documents/
`-- README.md
```

## Setup

1. Create and activate a virtual environment.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Add your OpenRouter key in `backend/.env`.

```env
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_MODEL=openai/gpt-4o-mini
```

Model options can be aliases or full OpenRouter model ids:

- `gpt` -> `openai/gpt-4o-mini`
- `claude` -> `anthropic/claude-3.5-sonnet`
- `deepseek` -> `deepseek/deepseek-chat`
- `llama` -> `meta-llama/llama-3.1-70b-instruct`

3. Run the backend. If port `8000` is already busy, use `8010`.

```powershell
uvicorn main:app --reload
# or
uvicorn main:app --reload --port 8010
```

4. Open the frontend.

You can open `frontend/index.html` directly in a browser. Direct file opens call `http://127.0.0.1:8010` by default, or you can override it with `?api=http://127.0.0.1:8000`.

For the cleanest API same-origin behavior, visit the FastAPI-served frontend:

```text
http://127.0.0.1:8010
```

Use `http://`, not `https://`, because Uvicorn is running a local HTTP development server.

## API Overview

- `POST /api/track` stores user behavior and returns popup trigger decisions
- `POST /api/popup-trigger` evaluates proactive engagement logic
- `POST /api/chat` runs the LangGraph AI chat workflow
- `GET /api/chats/{session_id}` returns saved chat history
- `POST /api/rag/search` retrieves relevant banking document chunks
- `POST /api/recommendations` creates product recommendations
- `POST /api/leads` captures consultation or recovery leads

Compatibility routes are also available: `/chat`, `/track`, `/analyze-behavior`, and `/capture-lead`.

## RAG Documents

Put PDFs, `.txt`, `.md`, or `.csv` banking documents in `documents/`. On startup, the app creates starter documents for FAQs, loan policy, credit cards, and investments if the folder is empty.

## Notes

- The assistant never asks for OTPs, PINs, CVV, passwords, or full card numbers.
- If OpenRouter is not configured, responses fall back to deterministic banking-safe answers.
- SQLite is created at `backend/database.db`.
