import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database import ActivityLog, Chat, Lead, Recommendation, User, get_db, init_db
from backend.langgraph_flow import run_banking_graph
from backend.models import (
    ActivityEvent,
    BehaviorTrackingRequest,
    ChatRequest,
    LeadCaptureRequest,
    PopupRequest,
    RAGSearchRequest,
    RecommendationRequest,
)
from backend.rag import rag_engine


init_db()

app = FastAPI(
    title="AI Banking Engagement Bot with RAG",
    description="Enterprise AI-powered banking engagement assistant using FastAPI, SQLite, LangGraph, OpenRouter, and RAG.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = PROJECT_ROOT / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
    assets_dir = FRONTEND_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")


# Lightweight in-memory activity cache for real-time trigger decisions.
session_events: Dict[str, List[dict]] = {}


def get_or_create_user(db: Session, session_id: str, language: str = "en") -> User:
    user = db.query(User).filter(User.session_id == session_id).first()
    if user:
        user.last_seen_at = datetime.utcnow()
        if language:
            user.preferred_language = language
    else:
        user = User(session_id=session_id, preferred_language=language)
        db.add(user)
    db.commit()
    db.refresh(user)
    return user


def save_recommendation(db: Session, session_id: str, recommendation: dict) -> None:
    if not recommendation:
        return
    row = Recommendation(
        session_id=session_id,
        product_type=recommendation.get("type", "banking"),
        product_name=recommendation.get("name", "Banking Assistance"),
        reason=recommendation.get("reason"),
        score=float(recommendation.get("score", 0.0) or 0.0),
    )
    db.add(row)
    db.commit()


def latest_events(session_id: str, limit: int = 25) -> List[dict]:
    return session_events.get(session_id, [])[-limit:]


def build_popup_state(payload: PopupRequest) -> dict:
    return {
        "session_id": payload.session_id,
        "page": payload.page,
        "message": "Analyze the user's current banking journey and decide whether to proactively engage.",
        "language": "en",
        "behavior": {
            "page": payload.page,
            "page_category": payload.page_category,
            "time_spent": payload.time_spent,
            "scroll_depth": payload.scroll_depth,
            "repeated_page_visits": payload.repeated_page_visits,
            "form_abandoned": payload.form_abandoned,
            "exit_intent": payload.exit_intent,
            "recent_events": payload.recent_events,
        },
    }


@app.get("/", tags=["Frontend"])
async def serve_home():
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/style.css", tags=["Frontend"])
async def serve_css():
    return FileResponse(str(FRONTEND_DIR / "style.css"))


@app.get("/modern-ai-assistant.css", tags=["Frontend"])
async def serve_modern_css():
    return FileResponse(str(FRONTEND_DIR / "modern-ai-assistant.css"))


@app.get("/script.js", tags=["Frontend"])
async def serve_js():
    return FileResponse(str(FRONTEND_DIR / "script.js"))


@app.get("/modern-ai-assistant.js", tags=["Frontend"])
async def serve_modern_js():
    return FileResponse(str(FRONTEND_DIR / "modern-ai-assistant.js"))


@app.get("/{page_name}.html", tags=["Frontend"])
async def serve_page(page_name: str):
    page = FRONTEND_DIR / f"{page_name}.html"
    if not page.exists():
        raise HTTPException(status_code=404, detail="Page not found")
    return FileResponse(str(page))


@app.get("/health", tags=["System"])
async def health():
    return {"status": "ok", "service": "AI Banking Engagement Bot with RAG"}


@app.post("/api/track", tags=["Tracking"])
async def track_activity(event: ActivityEvent, db: Session = Depends(get_db)):
    get_or_create_user(db, event.session_id)
    log = ActivityLog(
        session_id=event.session_id,
        page=event.page,
        event_type=event.event_type,
        element=event.element,
        time_spent=event.time_spent,
        scroll_depth=event.scroll_depth,
        form_id=event.form_id,
        form_abandoned=event.form_abandoned,
        metadata_json=json.dumps(event.metadata),
    )
    db.add(log)
    db.commit()

    session_events.setdefault(event.session_id, []).append(event.model_dump())
    trigger_payload = PopupRequest(
        session_id=event.session_id,
        page=event.page,
        page_category=event.metadata.get("page_category"),
        time_spent=event.time_spent,
        scroll_depth=event.scroll_depth,
        repeated_page_visits=sum(1 for item in latest_events(event.session_id) if item.get("page") == event.page),
        form_abandoned=event.form_abandoned,
        exit_intent=bool(event.metadata.get("exit_intent", False)),
        recent_events=latest_events(event.session_id),
    )
    trigger = await popup_trigger(trigger_payload, db)
    return {"status": "stored", "trigger": trigger, **(trigger or {})}


@app.post("/api/popup-trigger", tags=["Engagement"])
async def popup_trigger(payload: PopupRequest, db: Session = Depends(get_db)):
    get_or_create_user(db, payload.session_id)
    try:
        state = await run_banking_graph(build_popup_state(payload))
        return {
            "should_engage": state.get("should_engage", False),
            "message": state.get("engagement_message") or state.get("response"),
            "intent": state.get("intent"),
            "sentiment": state.get("sentiment"),
            "decision": state.get("decision"),
            "recommendation": state.get("recommendation"),
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Popup trigger failed: {exc}") from exc


@app.post("/api/chat", tags=["Chat"])
async def chat(request: ChatRequest, db: Session = Depends(get_db)):
    session_id = request.session_id or request.customer_id
    if not session_id:
        raise HTTPException(status_code=422, detail="session_id is required")

    get_or_create_user(db, session_id, request.language)
    db.add(Chat(session_id=session_id, role="user", message=request.message, language=request.language))
    db.commit()

    behavior = {"page": request.page or "chat", "time_spent": 0, "scroll_depth": 0}
    state = await run_banking_graph(
        {
            "session_id": session_id,
            "page": request.page or "chat",
            "message": request.message,
            "language": request.language,
            "model": request.model,
            "behavior": behavior,
        }
    )

    response = state.get("response", "I can help with banking products, applications, and support.")
    intent = state.get("intent")
    db.add(Chat(session_id=session_id, role="assistant", message=response, intent=intent, language=request.language))
    save_recommendation(db, session_id, state.get("recommendation", {}))
    db.commit()

    return {
        "session_id": session_id,
        "response": response,
        "intent": intent,
        "sentiment": state.get("sentiment"),
        "decision": state.get("decision"),
        "recommendation": state.get("recommendation"),
    }


@app.get("/api/chats/{session_id}", tags=["Chat"])
async def chat_history(session_id: str, db: Session = Depends(get_db)):
    rows = (
        db.query(Chat)
        .filter(Chat.session_id == session_id)
        .order_by(Chat.created_at.asc())
        .limit(100)
        .all()
    )
    return [{"role": row.role, "message": row.message, "created_at": row.created_at} for row in rows]


@app.post("/api/rag/search", tags=["RAG"])
async def rag_search(request: RAGSearchRequest):
    results = rag_engine.search(request.query, request.top_k, metadata_filter=request.metadata_filter)
    # Exclude product card and loan policy sources from RAG API results so
    # the chatbot shows only conversational/chat responses.
    blocked = {"cards.txt", "loan_policy.txt"}
    filtered = [item for item in results if item.get("source") not in blocked]
    return {"results": filtered}


@app.post("/api/recommendations", tags=["Recommendations"])
async def recommendations(request: RecommendationRequest, db: Session = Depends(get_db)):
    state = await run_banking_graph(
        {
            "session_id": request.session_id,
            "page": request.page or "recommendations",
            "message": request.intent or request.page or "recommend banking products",
            "behavior": {"page": request.page or "recommendations"},
        }
    )
    save_recommendation(db, request.session_id, state.get("recommendation", {}))
    return {
        "recommendation": state.get("recommendation"),
        "intent": state.get("intent"),
        "sentiment": state.get("sentiment"),
        "decision": state.get("decision"),
    }


@app.post("/api/upload-documents", tags=["Admin"])
async def upload_documents(files: list[UploadFile] = File(...)):
    from backend.rag import load_documents

    uploaded = []
    for file in files:
        destination = PROJECT_ROOT / "documents" / file.filename
        content = await file.read()
        destination.write_bytes(content)
        uploaded.append(file.filename)

    try:
        rag_engine.refresh()
    except Exception:
        pass

    return {"status": "ok", "uploaded": uploaded}


@app.get("/api/admin/chats", tags=["Admin"])
async def admin_chats(limit: int = 50, db: Session = Depends(get_db)):
    rows = db.query(Chat).order_by(Chat.created_at.desc()).limit(limit).all()
    return [
        {
            "session_id": row.session_id,
            "role": row.role,
            "message": row.message,
            "intent": row.intent,
            "created_at": row.created_at,
        }
        for row in rows
    ]


@app.get("/api/admin/analytics", tags=["Admin"])
async def admin_analytics(limit: int = 50, db: Session = Depends(get_db)):
    events = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit).all()
    return [
        {
            "session_id": row.session_id,
            "page": row.page,
            "event_type": row.event_type,
            "element": row.element,
            "time_spent": row.time_spent,
            "scroll_depth": row.scroll_depth,
            "form_abandoned": row.form_abandoned,
            "metadata_json": row.metadata_json,
            "created_at": row.created_at,
        }
        for row in events
    ]


@app.post("/api/leads", tags=["Admin Ready"])
async def capture_lead(request: LeadCaptureRequest, db: Session = Depends(get_db)):
    session_id = request.session_id or request.customer_id
    if not session_id:
        raise HTTPException(status_code=422, detail="session_id is required")
    user = get_or_create_user(db, session_id)
    user.name = request.name
    user.email = request.email
    user.phone = request.phone
    save_recommendation(
        db,
        session_id,
        {
            "type": "lead",
            "name": request.interested_product,
            "reason": "Customer submitted contact details for follow-up.",
            "score": 1.0,
        },
    )
    db.commit()
    return {"status": "captured", "message": "Thanks. A banking specialist can follow up with you shortly."}


# Backward-compatible routes for the existing script and earlier guide files.
@app.post("/track", tags=["Compatibility"])
async def track_compat(event: ActivityEvent, db: Session = Depends(get_db)):
    return await track_activity(event, db)


@app.post("/chat", tags=["Compatibility"])
async def chat_compat(request: ChatRequest, db: Session = Depends(get_db)):
    return await chat(request, db)


@app.post("/analyze-behavior", tags=["Compatibility"])
async def analyze_behavior(request: BehaviorTrackingRequest, db: Session = Depends(get_db)):
    session_id = request.customer_id
    popup = PopupRequest(
        session_id=session_id,
        page=request.page_name,
        time_spent=request.time_spent,
        scroll_depth=request.scroll_percentage,
        repeated_page_visits=1,
        form_abandoned=False,
        exit_intent=request.exit_intent,
        recent_events=[],
    )
    result = await popup_trigger(popup, db)
    return {
        "should_engage": result.get("should_engage"),
        "message": result.get("message"),
        "recommended_product": (result.get("recommendation") or {}).get("name"),
        "tone": "conversational",
    }


@app.post("/capture-lead", tags=["Compatibility"])
async def capture_lead_compat(request: LeadCaptureRequest, db: Session = Depends(get_db)):
    return await capture_lead(request, db)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
