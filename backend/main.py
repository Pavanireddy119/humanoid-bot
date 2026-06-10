import json
import re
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

from backend.database import ActivityLog, Chat, Lead, PageInteraction, Recommendation, User, get_db, init_db
from backend.langgraph_flow import run_banking_graph
from backend.models import (
    ActivityEvent,
    BehaviorTrackingRequest,
    ChatRequest,
    ContextRequest,
    LeadCaptureRequest,
    PageUnderstandingRequest,
    PageSummaryRequest,
    PopupRequest,
    RAGSearchRequest,
    RecommendationRequest,
)
from backend.rag import SUPPORTED_DOCUMENT_SUFFIXES, rag_engine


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


PAGE_PROFILES = {
    "home": {
        "topic": "Digital Banking",
        "summary": "This page introduces NexGen Bank's digital banking experience, product discovery, AI assistance, account opening, loans, cards, investments, and support.",
        "highlights": [
            {"label": "Services", "value": "Savings accounts, loans, credit cards, investments, and support."},
            {"label": "Digital Support", "value": "24/7 AI support and guided product recommendations."},
            {"label": "Security", "value": "Bank-grade security, transaction alerts, and fraud protection messaging."},
            {"label": "Next Step", "value": "Explore loans, compare cards, or open an account."},
        ],
        "insight": "This page is best for customers who are still deciding which banking product they need.",
        "actions": ["Explore Loans", "Compare Cards", "Open Account", "Ask AI"],
    },
    "loans": {
        "topic": "Loans",
        "summary": "This page compares home, personal, and auto loans with EMI, tenure, fees, repayment comfort, eligibility, and frequently asked loan questions.",
        "highlights": [
            {"label": "Interest Rate", "value": "Personal loans start around 8% p.a.; home loans start around 6.5% p.a. based on profile."},
            {"label": "Loan Amount", "value": "Personal loans: Rs. 50,000 to Rs. 25 lakhs. Home loans: Rs. 5 lakhs to Rs. 5 crores."},
            {"label": "Eligibility", "value": "Income, employment history, age, credit score, and existing obligations are considered."},
            {"label": "Processing Fee", "value": "Usually 0.5% to 2% depending on the loan type."},
        ],
        "insight": "A personal loan is suited for quick unsecured needs, while a home loan is better for long-tenure property funding.",
        "actions": ["Explain Loan Eligibility", "Required Documents", "Calculate EMI", "Ask AI"],
    },
    "cards": {
        "topic": "Credit Cards",
        "summary": "This page presents credit card choices such as cashback, travel rewards, and premium cards with benefits, fees, rewards, and eligibility guidance.",
        "highlights": [
            {"label": "Best Fit", "value": "Cashback cards suit everyday online shopping and utilities."},
            {"label": "Rewards", "value": "Travel cards offer reward points, lounge access, and travel benefits."},
            {"label": "Eligibility", "value": "Stable income, age 21+, and a healthy credit score are typically required."},
            {"label": "Fees", "value": "Annual fees vary by card tier and may be waived by spend milestones."},
        ],
        "insight": "The Rewards Credit Card may be suitable for customers who frequently shop online or want recurring cashback.",
        "actions": ["Compare Cards", "Explain Rewards", "Check Eligibility", "Ask AI"],
    },
    "investments": {
        "topic": "Investments",
        "summary": "This page explains savings and investment options including fixed deposits, recurring deposits, mutual funds, risk profile, returns, and time horizon.",
        "highlights": [
            {"label": "Savings", "value": "Savings accounts support daily banking and emergency funds."},
            {"label": "Fixed Deposits", "value": "FDs offer predictable returns for risk-averse customers."},
            {"label": "Mutual Funds", "value": "Market-linked funds suit longer-term wealth creation with risk."},
            {"label": "Planning", "value": "Choose based on goal, time horizon, liquidity, and risk tolerance."},
        ],
        "insight": "FDs are suitable for conservative goals, while mutual funds fit customers with a longer horizon and market-risk comfort.",
        "actions": ["Compare FD vs RD", "Explain Risk", "Plan Investment", "Ask AI"],
    },
    "accounts": {
        "topic": "Account Opening",
        "summary": "This page compares savings, current, and premium accounts, including benefits, eligibility, KYC documents, and account-opening steps.",
        "highlights": [
            {"label": "Savings Account", "value": "Designed for personal banking, deposits, payments, and interest earnings."},
            {"label": "Current Account", "value": "Designed for businesses with frequent transactions and cash-flow needs."},
            {"label": "Premium Account", "value": "Adds relationship benefits, preferential service, and enhanced limits."},
            {"label": "KYC", "value": "Identity proof, address proof, PAN, photograph, and verification are typically required."},
        ],
        "insight": "Choose an account based on transaction frequency, balance comfort, and the service benefits you value.",
        "actions": ["Required Documents", "KYC Guide", "Account Comparison", "Chat with ADYA"],
    },
}


def normalize_page_name(page: str) -> str:
    name = (page or "home").lower().replace(".html", "").strip("/")
    return name or "home"


def infer_journey_intent(navigation_path: List[str]) -> dict:
    normalized = [normalize_page_name(item) for item in navigation_path if item]
    joined = " ".join(normalized)
    scores = {
        "Home Loans": joined.count("home") + joined.count("loan") + joined.count("emi") + joined.count("faq"),
        "Personal Loans": joined.count("personal") + joined.count("loan") + joined.count("emi"),
        "Credit Cards": joined.count("card") + joined.count("credit") + joined.count("reward"),
        "Investments": joined.count("invest") + joined.count("fd") + joined.count("deposit"),
    }
    intent, score = max(scores.items(), key=lambda item: item[1])
    if score < 2:
        return {"intent": None, "message": None}
    return {
        "intent": intent,
        "message": f"Based on your browsing activity, {intent} seem most relevant to you. Would you like a quick summary of eligibility and required documents?",
    }


def extract_dynamic_highlights(page_text: str) -> List[dict]:
    patterns = [
        ("Interest Rate", r"(?:interest rate|rate)[:\s-]*([^\n.]{2,80})"),
        ("Loan Amount", r"(?:loan amount|amount)[:\s-]*([^\n.]{2,80})"),
        ("Eligibility", r"(?:eligibility|eligible)[:\s-]*([^\n.]{2,100})"),
        ("Processing Fee", r"(?:processing fee|fee)[:\s-]*([^\n.]{2,80})"),
    ]
    highlights = []
    for label, pattern in patterns:
        match = re.search(pattern, page_text or "", flags=re.IGNORECASE)
        if match:
            value = " ".join(match.group(1).split())
            highlights.append({"label": label, "value": value[:140]})
    return highlights


def build_page_understanding(payload: PageUnderstandingRequest) -> dict:
    page_name = normalize_page_name(payload.page)
    profile = PAGE_PROFILES.get(page_name, PAGE_PROFILES["home"])
    dynamic_highlights = extract_dynamic_highlights(payload.page_text)
    highlights = dynamic_highlights or profile["highlights"]
    journey = infer_journey_intent(payload.navigation_path)

    rag_query = (
        "savings current premium account opening KYC identity address PAN documents benefits"
        if page_name == "accounts"
        else f"{profile['topic']} eligibility documents interest fee benefits"
    )
    if page_name == "accounts":
        rag_results = [
            item for item in rag_engine.documents
            if item.get("source") in {"account_opening_kyc.txt", "savings_accounts.txt"}
        ][:2]
    else:
        rag_results = rag_engine.search(rag_query, top_k=2)
    sources = [
        {"source": item.get("source", "knowledge-base"), "snippet": " ".join(item.get("text", "").split())[:220]}
        for item in rag_results
    ]

    recommendation_message = journey.get("message")
    if not recommendation_message:
        recommendation_message = f"I see you are exploring {profile['topic']}. I can summarize key details, explain eligibility, list required documents, or answer a specific question."

    return {
        "page": page_name,
        "topic": profile["topic"],
        "summary": profile["summary"],
        "highlights": highlights[:4],
        "insight": profile["insight"],
        "actions": profile["actions"],
        "intent": journey.get("intent") or profile["topic"],
        "recommendation": {
            "type": page_name,
            "name": journey.get("intent") or profile["topic"],
            "reason": recommendation_message,
            "score": 0.88 if journey.get("intent") else 0.72,
        },
        "message": recommendation_message,
        "sources": sources,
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


@app.get("/behavior-tracking.js", tags=["Frontend"])
async def serve_behavior_tracking_js():
    return FileResponse(str(FRONTEND_DIR / "behavior-tracking.js"))


@app.get("/intent-prediction.js", tags=["Frontend"])
async def serve_intent_prediction_js():
    return FileResponse(str(FRONTEND_DIR / "intent-prediction.js"))


@app.get("/magic-pointer-trigger.js", tags=["Frontend"])
async def serve_magic_pointer_trigger_js():
    return FileResponse(str(FRONTEND_DIR / "magic-pointer-trigger.js"))


@app.get("/magic-pointer-system.js", tags=["Frontend"])
async def serve_magic_pointer_system_js():
    return FileResponse(str(FRONTEND_DIR / "magic-pointer-system.js"))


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


@app.post("/api/page-understanding", tags=["AI Page Understanding"])
async def page_understanding(payload: PageUnderstandingRequest, db: Session = Depends(get_db)):
    get_or_create_user(db, payload.session_id)
    result = build_page_understanding(payload)
    save_recommendation(db, payload.session_id, result.get("recommendation", {}))
    return result


@app.post("/context", tags=["Context"])
async def context(request: ContextRequest, db: Session = Depends(get_db)):
    get_or_create_user(db, request.session_id)
    context_data = request.model_dump()
    db.add(
        PageInteraction(
            session_id=request.session_id,
            page=request.currentPage,
            hovered_element=request.hoveredElement,
            selected_product=request.selectedProduct,
            user_intent=request.userIntent,
            context_json=json.dumps(context_data),
        )
    )
    db.commit()
    return {
        "status": "stored",
        "context": context_data,
        "suggested_intent": request.userIntent or request.selectedProduct or normalize_page_name(request.currentPage),
    }


@app.post("/page-summary", tags=["Context"])
async def page_summary(request: PageSummaryRequest, db: Session = Depends(get_db)):
    result = await page_understanding(
        PageUnderstandingRequest(
            session_id=request.session_id,
            page=request.page,
            page_title=request.page_title,
            page_text=request.page_text,
            navigation_path=request.navigation_path,
        ),
        db,
    )
    return {
        "page": result["page"],
        "topic": result["topic"],
        "summary": result["summary"],
        "highlights": result["highlights"],
        "sources": result["sources"],
    }


@app.post("/api/chat", tags=["Chat"])
async def chat(request: ChatRequest, db: Session = Depends(get_db)):
    session_id = request.session_id or request.customer_id
    if not session_id:
        raise HTTPException(status_code=422, detail="session_id is required")

    get_or_create_user(db, session_id, request.language)
    db.add(Chat(session_id=session_id, role="user", message=request.message, language=request.language))
    db.commit()
    recent_chats = (
        db.query(Chat)
        .filter(Chat.session_id == session_id)
        .order_by(Chat.created_at.desc())
        .limit(8)
        .all()
    )
    conversation_history = [
        {"role": row.role, "message": row.message}
        for row in reversed(recent_chats)
    ]

    behavior = {"page": request.page or "chat", "time_spent": 0, "scroll_depth": 0}
    state = await run_banking_graph(
        {
            "session_id": session_id,
            "page": request.page or "chat",
            "message": request.message,
            "language": request.language,
            "model": request.model,
            "behavior": behavior,
            "conversation_history": conversation_history,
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
    return {"results": results}


@app.post("/rag/query", tags=["RAG"])
async def rag_query(request: RAGSearchRequest):
    results = rag_engine.search(request.query, request.top_k, metadata_filter=request.metadata_filter)
    if not results:
        return {
            "answer": "I could not find supporting information in the banking knowledge base.",
            "results": [],
            "grounded": False,
        }
    evidence = "\n\n".join(item.get("text", "") for item in results[:4])
    state = await run_banking_graph(
        {
            "session_id": "rag-query",
            "page": "knowledge-base",
            "message": request.query,
            "behavior": {"page": "knowledge-base"},
            "rag_context": evidence,
        }
    )
    return {"answer": state.get("response"), "results": results, "grounded": True}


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


@app.post("/recommendation", tags=["Compatibility"])
async def recommendation(request: RecommendationRequest, db: Session = Depends(get_db)):
    return await recommendations(request, db)


@app.post("/api/upload-documents", tags=["Admin"])
async def upload_documents(files: list[UploadFile] = File(...)):
    uploaded = []
    for file in files:
        safe_name = Path(file.filename or "").name
        if not safe_name:
            raise HTTPException(status_code=400, detail="Uploaded file must have a filename")
        if Path(safe_name).suffix.lower() not in SUPPORTED_DOCUMENT_SUFFIXES:
            supported = ", ".join(sorted(SUPPORTED_DOCUMENT_SUFFIXES))
            raise HTTPException(status_code=400, detail=f"Unsupported document type. Supported: {supported}")
        documents_dir = PROJECT_ROOT / "documents"
        documents_dir.mkdir(exist_ok=True)
        destination = documents_dir / safe_name
        content = await file.read()
        destination.write_bytes(content)
        uploaded.append(safe_name)

    try:
        rag_engine.refresh()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Documents uploaded but RAG refresh failed: {exc}") from exc

    return {"status": "ok", "uploaded": uploaded}


@app.post("/documents/upload", tags=["Compatibility"])
async def upload_documents_compat(files: list[UploadFile] = File(...)):
    return await upload_documents(files)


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


@app.get("/analytics", tags=["Compatibility"])
async def analytics(db: Session = Depends(get_db)):
    total_conversations = db.query(Chat).filter(Chat.role == "user").count()
    active_users = db.query(User).count()
    total_leads = db.query(Lead).count()
    popup_events = db.query(ActivityLog).filter(ActivityLog.event_type.in_(["popup_impression", "popup_click", "initial_welcome", "exit_intent"])).count()
    recent_questions = (
        db.query(Chat.message)
        .filter(Chat.role == "user")
        .order_by(Chat.created_at.desc())
        .limit(10)
        .all()
    )
    product_interest_rows = (
        db.query(Recommendation.product_type, Recommendation.product_name, Recommendation.score)
        .order_by(Recommendation.created_at.desc())
        .limit(10)
        .all()
    )
    return {
        "total_conversations": total_conversations,
        "active_users": active_users,
        "total_leads": total_leads,
        "popup_events": popup_events,
        "most_recent_questions": [row.message for row in recent_questions],
        "product_interest": [
            {"type": row.product_type, "name": row.product_name, "score": row.score}
            for row in product_interest_rows
        ],
    }


@app.post("/api/leads", tags=["Admin Ready"])
async def capture_lead(request: LeadCaptureRequest, db: Session = Depends(get_db)):
    session_id = request.session_id or request.customer_id
    if not session_id:
        raise HTTPException(status_code=422, detail="session_id is required")
    user = get_or_create_user(db, session_id)
    user.name = request.name
    user.email = request.email
    user.phone = request.phone
    db.add(
        Lead(
            session_id=session_id,
            customer_id=request.customer_id,
            name=request.name,
            email=request.email,
            phone=request.phone,
            interested_product=request.interested_product,
        )
    )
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


@app.post("/lead", tags=["Compatibility"])
async def lead(request: LeadCaptureRequest, db: Session = Depends(get_db)):
    return await capture_lead(request, db)


@app.get("/recommendations", tags=["Compatibility"])
async def recommendations_compat(
    session_id: str,
    page: str = "recommendations",
    intent: str = "recommend banking products",
    db: Session = Depends(get_db),
):
    existing = (
        db.query(Recommendation)
        .filter(Recommendation.session_id == session_id)
        .order_by(Recommendation.created_at.desc())
        .limit(5)
        .all()
    )
    if existing:
        return {
            "recommendations": [
                {
                    "type": row.product_type,
                    "name": row.product_name,
                    "reason": row.reason,
                    "score": row.score,
                    "created_at": row.created_at,
                }
                for row in existing
            ]
        }

    result = await recommendations(RecommendationRequest(session_id=session_id, page=page, intent=intent), db)
    recommendation = result.get("recommendation")
    return {"recommendations": [recommendation] if recommendation else []}


# Backward-compatible routes for the existing script and earlier guide files.
@app.post("/track", tags=["Compatibility"])
async def track_compat(event: ActivityEvent, db: Session = Depends(get_db)):
    return await track_activity(event, db)


@app.post("/activity", tags=["Compatibility"])
async def activity(event: ActivityEvent, db: Session = Depends(get_db)):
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
