from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


# ==================== Activity Enums ====================
class ActivityEventType(str, Enum):
    PAGE_VISIT = "page_visit"
    BUTTON_CLICK = "button_click"
    SCROLL = "scroll"
    TIME_SPENT = "time_spent"
    LINK_CLICK = "link_click"
    FORM_INTERACT = "form_interact"
    SUGGESTION_SHOWN = "suggestion_shown"
    SUGGESTION_CLICKED = "suggestion_clicked"
    SUGGESTION_DISMISSED = "suggestion_dismissed"
    CHAT_OPENED = "chat_opened"
    CHAT_MESSAGE_SENT = "chat_message_sent"
    DOCUMENT_VIEWED = "document_viewed"


class PageType(str, Enum):
    HOME = "home"
    LOANS = "loans"
    CARDS = "cards"
    INVESTMENTS = "investments"
    SUPPORT = "support"
    ACCOUNT = "account"
    DASHBOARD = "dashboard"


class ProductType(str, Enum):
    HOME_LOAN = "home_loan"
    PERSONAL_LOAN = "personal_loan"
    AUTO_LOAN = "auto_loan"
    CREDIT_CARD = "credit_card"
    SAVINGS_ACCOUNT = "savings_account"
    CHECKING_ACCOUNT = "checking_account"
    INVESTMENT_PRODUCT = "investment_product"
    OTHER = "other"


class SuggestionType(str, Enum):
    HELP_OFFER = "help_offer"
    PRODUCT_RECOMMENDATION = "product_recommendation"
    DOCUMENT_HELP = "document_help"
    ELIGIBILITY_CHECK = "eligibility_check"
    RE_ENGAGEMENT = "re_engagement"
    PERSONALIZED_INSIGHT = "personalized_insight"
    PROCESS_GUIDE = "process_guide"


# ==================== Activity Tracking Models ====================
class ActivityMetadata(BaseModel):
    button_name: Optional[str] = None
    element_id: Optional[str] = None
    page_title: Optional[str] = None
    referrer: Optional[str] = None
    scroll_depth: Optional[float] = None
    device_type: Optional[str] = None
    extra: Optional[Dict[str, Any]] = None


class ActivityEventRequest(BaseModel):
    """Incoming activity event from frontend"""
    user_id: str
    session_id: str
    event_type: ActivityEventType
    page: PageType
    product_type: Optional[ProductType] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    duration: Optional[int] = None  # In seconds
    metadata: Optional[ActivityMetadata] = None
    
    class Config:
        schema_extra = {
            "example": {
                "user_id": "user_123",
                "session_id": "session_456",
                "event_type": "page_visit",
                "page": "loans",
                "product_type": "home_loan",
                "timestamp": "2024-06-03T10:30:00Z",
                "duration": 45,
                "metadata": {
                    "button_name": "Check Eligibility",
                    "scroll_depth": 0.65
                }
            }
        }


class BehaviorTrackingRequest(BaseModel):
    """Batch activity tracking"""
    user_id: str
    session_id: str
    activities: List[ActivityEventRequest]


# ==================== User Behavior Profile Models ====================
class UserBehaviorProfile(BaseModel):
    """User's behavioral profile for personalization"""
    user_id: str
    total_sessions: int = 0
    total_session_duration: int = 0  # seconds
    pages_visited: List[PageType] = []
    products_explored: List[ProductType] = []
    most_viewed_product: Optional[ProductType] = None
    last_activity_timestamp: Optional[datetime] = None
    engagement_score: float = 0.0  # 0-100
    banking_needs: List[str] = []  # Inferred needs
    is_first_time_visitor: bool = True
    days_since_last_visit: Optional[int] = None
    average_session_duration: int = 0  # seconds
    preferred_products: List[ProductType] = []


# ==================== Suggestion Models ====================
class ActionButton(BaseModel):
    label: str
    action_id: str
    icon: Optional[str] = None
    description: Optional[str] = None


class SuggestionContent(BaseModel):
    """Contextual suggestion content"""
    title: str
    description: str
    emoji: str = "💡"
    actions: List[ActionButton]
    urgency_level: int = 0  # 0=normal, 1=medium, 2=high


class SuggestionResponse(BaseModel):
    """Suggestion to show to user"""
    suggestion_id: str
    user_id: str
    type: SuggestionType
    content: SuggestionContent
    confidence_score: float  # 0-1
    triggered_by: str  # Rule name
    expires_in_seconds: int = 300  # Default 5 minutes
    dismissible: bool = True
    show_animation: str = "slide-up"  # Animation type
    
    class Config:
        schema_extra = {
            "example": {
                "suggestion_id": "sugg_789",
                "user_id": "user_123",
                "type": "help_offer",
                "content": {
                    "title": "Need help with Home Loans?",
                    "description": "I noticed you're exploring home loans. I can help with eligibility check or EMI calculation.",
                    "emoji": "💡",
                    "actions": [
                        {"label": "Eligibility", "action_id": "check_eligibility"},
                        {"label": "EMI Calculator", "action_id": "show_emi_calc"},
                        {"label": "Not Now", "action_id": "dismiss"}
                    ]
                },
                "confidence_score": 0.92,
                "triggered_by": "extended_page_viewing",
                "expires_in_seconds": 300
            }
        }


# ==================== Chat & RAG Models ====================
class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    sources: Optional[List[str]] = None  # Referenced documents


class ChatRequest(BaseModel):
    user_id: str
    session_id: str
    message: str
    conversation_history: Optional[List[ChatMessage]] = []
    
    class Config:
        schema_extra = {
            "example": {
                "user_id": "user_123",
                "session_id": "session_456",
                "message": "What documents do I need for a home loan?",
                "conversation_history": []
            }
        }


class DocumentReference(BaseModel):
    document_id: str
    document_name: str
    relevance_score: float
    excerpt: str


class ChatResponse(BaseModel):
    message_id: str
    response: str
    sources: List[DocumentReference]
    confidence: float
    follow_up_suggestions: Optional[List[str]] = None
    
    class Config:
        schema_extra = {
            "example": {
                "message_id": "msg_123",
                "response": "For a home loan, you typically need...",
                "sources": [
                    {
                        "document_id": "doc_1",
                        "document_name": "Home Loan Requirements",
                        "relevance_score": 0.95,
                        "excerpt": "Required documents..."
                    }
                ],
                "confidence": 0.87
            }
        }


class RAGSearchRequest(BaseModel):
    query: str
    top_k: int = 5
    document_type: Optional[str] = None


class PageUnderstandingRequest(BaseModel):
    """Request to get AI summary of current page"""
    page: PageType
    product_type: Optional[ProductType] = None
    page_content: Optional[str] = None


class PageSummaryResponse(BaseModel):
    page: PageType
    summary: str
    key_products: List[str]
    key_features: List[str]
    suggested_next_steps: List[str]
    relevant_faq: Optional[List[ChatMessage]] = None


# ==================== Personalization Models ====================
class PersonalizationContext(BaseModel):
    """Context for generating personalized content"""
    user_profile: UserBehaviorProfile
    current_page: PageType
    time_on_page: int  # seconds
    session_duration: int  # seconds
    products_viewed_in_session: List[ProductType]
    last_suggestions_shown: List[str]  # Recent suggestion IDs


class RecommendationRequest(BaseModel):
    user_id: str
    context: PersonalizationContext
    max_recommendations: int = 3


class PersonalizedRecommendation(BaseModel):
    product_type: ProductType
    product_name: str
    reason: str
    confidence: float
    features: List[str]
    cta_text: str  # Call-to-action text
    cta_action: str


class RecommendationResponse(BaseModel):
    recommendations: List[PersonalizedRecommendation]
    personalization_reason: str


# ==================== Lead Capture Models ====================
class LeadCaptureRequest(BaseModel):
    user_id: str
    session_id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    name: Optional[str] = None
    interested_product: ProductType
    source: str = "suggestion"


class LeadCaptureResponse(BaseModel):
    lead_id: str
    message: str
    next_action: str


# ==================== Popup/Modal Models ====================
class PopupRequest(BaseModel):
    user_id: str
    page: PageType
    popup_type: str


# ==================== User Session Models ====================
class UserSessionStart(BaseModel):
    user_id: str
    session_id: str
    device_type: str
    browser: str
    is_returning_user: bool


class UserSessionResponse(BaseModel):
    user_id: str
    session_id: str
    message: str
    initial_suggestion: Optional[SuggestionResponse] = None


# ==================== Analytics & Feedback Models ====================
class SuggestionFeedback(BaseModel):
    suggestion_id: str
    user_id: str
    action: str  # "clicked", "dismissed", "ignored"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ConversationAnalytics(BaseModel):
    user_id: str
    session_id: str
    total_messages: int
    average_response_time: float
    user_satisfaction: Optional[int]  # 1-5 rating
    topics_discussed: List[str]


# ==================== Admin/Analytics Models ====================
class SuggestionPerformance(BaseModel):
    """Performance metrics for a suggestion rule"""
    suggestion_type: SuggestionType
    total_shown: int
    total_clicked: int
    total_dismissed: int
    click_through_rate: float
    average_confidence: float
    conversion_rate: Optional[float] = None


class EngagementMetrics(BaseModel):
    """Overall engagement metrics"""
    total_users: int
    total_sessions: int
    average_session_duration: int
    suggestion_performance: List[SuggestionPerformance]
    top_products: List[Dict[str, Any]]
    chat_message_count: int
    average_chat_satisfaction: float
