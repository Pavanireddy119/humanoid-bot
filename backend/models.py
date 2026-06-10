from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ActivityEvent(BaseModel):
    session_id: str
    page: str
    event_type: str = Field(..., examples=["page_visit", "click", "scroll", "time_spent", "form_abandon"])
    element: Optional[str] = None
    time_spent: float = 0
    scroll_depth: float = 0
    form_id: Optional[str] = None
    form_abandoned: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)


class BehaviorTrackingRequest(BaseModel):
    customer_id: str
    page_name: str
    time_spent: float = 0
    mouse_activity: str = "active"
    scroll_percentage: float = 0
    exit_intent: bool = False


class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    customer_id: Optional[str] = None
    message: str
    language: str = "en"
    page: Optional[str] = None
    model: Optional[str] = None


class PopupRequest(BaseModel):
    session_id: str
    page: str
    page_category: Optional[str] = None
    time_spent: float = 0
    scroll_depth: float = 0
    repeated_page_visits: int = 0
    form_abandoned: bool = False
    exit_intent: bool = False
    recent_events: List[Dict[str, Any]] = Field(default_factory=list)


class PageUnderstandingRequest(BaseModel):
    session_id: str
    page: str
    page_title: Optional[str] = None
    page_text: str = ""
    url: Optional[str] = None
    navigation_path: List[str] = Field(default_factory=list)


class ContextRequest(BaseModel):
    session_id: str
    currentPage: str = "home"
    hoveredElement: Optional[str] = None
    selectedProduct: Optional[str] = None
    timeSpent: float = 0
    scrollDepth: float = 0
    userIntent: Optional[str] = None
    navigationPath: List[str] = Field(default_factory=list)
    recentContent: List[str] = Field(default_factory=list)


class PageSummaryRequest(BaseModel):
    session_id: str
    page: str
    page_title: Optional[str] = None
    page_text: str = ""
    navigation_path: List[str] = Field(default_factory=list)


class RecommendationRequest(BaseModel):
    session_id: str
    intent: Optional[str] = None
    page: Optional[str] = None


class LeadCaptureRequest(BaseModel):
    session_id: Optional[str] = None
    customer_id: Optional[str] = None
    name: str
    email: str
    phone: str
    interested_product: str


class RAGSearchRequest(BaseModel):
    query: str
    top_k: int = 4
    metadata_filter: Optional[Dict[str, Any]] = None


class ActivityResponse(BaseModel):
    status: str
    trigger: Dict[str, Any]


class ChatHistoryItem(BaseModel):
    role: str
    message: str
    created_at: datetime
