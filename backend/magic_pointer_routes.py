"""
Enhanced FastAPI Endpoints for Magic Pointer System
API routes for activity tracking, suggestions, chat, and personalization
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from backend.database import get_db, User, ActivityLog, Suggestion as SuggestionModel
from backend.magic_pointer_models import (
    ActivityEventRequest, BehaviorTrackingRequest, ChatRequest, ChatResponse,
    SuggestionResponse, PageSummaryResponse, PersonalizedRecommendation,
    RecommendationResponse, RecommendationRequest, PersonalizationContext,
    UserBehaviorProfile, SuggestionFeedback, PageUnderstandingRequest
)
from backend.behavior_tracker import BehaviorTracker, PageContextAnalyzer
from backend.magic_pointer_engine import MagicPointerEngine
from backend.rag import rag_engine

router = APIRouter(prefix="/api", tags=["magic-pointer"])
magic_engine = MagicPointerEngine()


# ==================== Activity Tracking Endpoints ====================

@router.post("/track-activity")
async def track_activity(
    request: BehaviorTrackingRequest,
    db: Session = Depends(get_db)
):
    """
    Track user activities and generate suggestions
    """
    try:
        suggestions = []
        
        # Process each activity
        for activity in request.activities:
            result = BehaviorTracker.log_activity(db, activity)
            
            # Check if we should generate a suggestion
            if activity.event_type.value in ["page_visit", "button_click", "time_spent"]:
                # Get session activities
                session_activities = BehaviorTracker.get_session_activities(db, activity.session_id)
                session_activities_dicts = [
                    {
                        "event_type": a.event_type,
                        "page": a.page,
                        "product": a.product_type,
                        "metadata": eval(a.metadata) if a.metadata else {}
                    }
                    for a in session_activities
                ]
                
                # Generate suggestion
                suggestion = magic_engine.generate_suggestion(
                    db=db,
                    user_id=request.user_id,
                    session_id=request.session_id,
                    current_page=activity.page,
                    product_type=activity.product_type,
                    time_on_page=activity.duration or 0,
                    session_activities=session_activities_dicts
                )
                
                if suggestion:
                    # Store suggestion in database
                    suggestion_model = SuggestionModel(
                        user_id=request.user_id,
                        suggestion_id=suggestion.suggestion_id,
                        suggestion_type=suggestion.type.value,
                        content=suggestion.content.dict(),
                        confidence_score=suggestion.confidence_score,
                        triggered_by=suggestion.triggered_by
                    )
                    db.add(suggestion_model)
                    db.commit()
                    suggestions.append(suggestion)
        
        return {
            "status": "success",
            "activities_logged": len(request.activities),
            "suggestion": suggestions[0].dict() if suggestions else None,
            "suggestions_count": len(suggestions)
        }
    
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Suggestion Endpoints ====================

@router.get("/suggestions/{user_id}")
async def get_suggestions(
    user_id: str,
    db: Session = Depends(get_db)
):
    """
    Get current suggestions for a user
    """
    try:
        suggestions = db.query(SuggestionModel).filter(
            SuggestionModel.user_id == user_id,
            SuggestionModel.shown_at.isnull() == True  # Not shown yet
        ).all()
        
        return {
            "user_id": user_id,
            "suggestions": [s.dict() for s in suggestions],
            "count": len(suggestions)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/suggestion-feedback")
async def log_suggestion_feedback(
    feedback: SuggestionFeedback,
    db: Session = Depends(get_db)
):
    """
    Log user feedback on suggestions (clicked, dismissed, ignored)
    """
    try:
        suggestion = db.query(SuggestionModel).filter(
            SuggestionModel.suggestion_id == feedback.suggestion_id
        ).first()
        
        if not suggestion:
            raise HTTPException(status_code=404, detail="Suggestion not found")
        
        # Update suggestion with interaction
        suggestion.user_action = feedback.action
        suggestion.action_timestamp = feedback.timestamp
        db.commit()
        
        return {
            "status": "success",
            "message": f"Suggestion feedback recorded: {feedback.action}"
        }
    
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Chat Endpoints ====================

@router.post("/chat")
async def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Send a message to RAG chatbot and get response
    """
    try:
        # Search knowledge base
        search_results = rag_engine.search(request.message, top_k=5)
        
        # Get RAG response
        response = rag_engine.generate_response(
            query=request.message,
            context=search_results
        )
        
        # Extract sources from search results
        sources = [
            {
                "document_id": result.get("id", "unknown"),
                "document_name": result.get("metadata", {}).get("source", "Document"),
                "relevance_score": result.get("distance", 0),
                "excerpt": result.get("content", "")[:200]
            }
            for result in search_results[:3]
        ]
        
        chat_response = ChatResponse(
            message_id=f"msg_{datetime.utcnow().timestamp()}",
            response=response,
            sources=sources,
            confidence=0.85,
            follow_up_suggestions=None
        )
        
        return chat_response.dict()
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversation-history/{user_id}/{session_id}")
async def get_conversation_history(
    user_id: str,
    session_id: str,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    Get chat conversation history for a user session
    """
    try:
        # TODO: Fetch from Chat table in database
        return {
            "user_id": user_id,
            "session_id": session_id,
            "messages": [],
            "count": 0
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== User Profile Endpoints ====================

@router.get("/user-profile/{user_id}")
async def get_user_profile(
    user_id: str,
    db: Session = Depends(get_db)
):
    """
    Get user behavior profile and analytics
    """
    try:
        profile = BehaviorTracker.get_user_profile(db, user_id)
        
        return {
            "user_id": user_id,
            "profile": profile.dict()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Page Analysis Endpoints ====================

@router.post("/page-summary")
async def get_page_summary(
    request: PageUnderstandingRequest
):
    """
    Get AI-generated summary of current page
    """
    try:
        page_context = PageContextAnalyzer.get_page_context(request.page, request.product_type)
        
        # Generate summary using LLM
        summary = f"""You are currently viewing the {page_context['page_name']} section. 
        {page_context['description']}
        
        Featured products: {', '.join(page_context['typical_products'])}
        
        This page provides information about banking products and services. 
        You can explore features, compare options, and apply for products.
        """
        
        response = PageSummaryResponse(
            page=request.page,
            summary=summary,
            key_products=page_context["typical_products"],
            key_features=[
                "Easy to understand product information",
                "Comparison tools",
                "Quick application process",
                "Instant eligibility check"
            ],
            suggested_next_steps=[
                "Explore product details",
                "Check eligibility",
                "Compare options",
                "Apply now"
            ]
        )
        
        return response.dict()
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Recommendations Endpoints ====================

@router.post("/recommendations")
async def get_recommendations(
    request: RecommendationRequest,
    db: Session = Depends(get_db)
):
    """
    Get personalized product recommendations
    """
    try:
        profile = request.context.user_profile
        
        # Generate recommendations based on profile
        recommendations = []
        
        if "Loan_Interested" in profile.banking_needs:
            recommendations.append(
                PersonalizedRecommendation(
                    product_type="home_loan",
                    product_name="NexGen Home Loans",
                    reason="You've shown strong interest in home loans",
                    confidence=0.92,
                    features=[
                        "Competitive interest rates",
                        "Fast approval process",
                        "Flexible repayment options"
                    ],
                    cta_text="Check Eligibility",
                    cta_action="check_eligibility"
                )
            )
        
        if "Credit_Card_Interested" in profile.banking_needs:
            recommendations.append(
                PersonalizedRecommendation(
                    product_type="credit_card",
                    product_name="Premium Credit Card",
                    reason="Based on your browsing behavior",
                    confidence=0.88,
                    features=[
                        "Unlimited rewards",
                        "Travel benefits",
                        "Premium lounge access"
                    ],
                    cta_text="Apply Now",
                    cta_action="apply_card"
                )
            )
        
        response = RecommendationResponse(
            recommendations=recommendations[:request.max_recommendations],
            personalization_reason="Based on your recent banking activity and interests"
        )
        
        return response.dict()
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Session Endpoints ====================

@router.post("/initialize-session")
async def initialize_session(
    user_id: str,
    session_id: str,
    db: Session = Depends(get_db)
):
    """
    Initialize a new user session
    """
    try:
        # Check if user exists
        user = db.query(User).filter(User.user_id == user_id).first()
        if not user:
            user = User(user_id=user_id, first_visit_date=datetime.utcnow())
            db.add(user)
            db.commit()
        
        # Get user profile
        profile = BehaviorTracker.get_user_profile(db, user_id)
        
        # Generate initial suggestion if returning user
        initial_suggestion = None
        if not profile.is_first_time_visitor and profile.days_since_last_visit and profile.days_since_last_visit > 7:
            # Generate re-engagement suggestion
            from backend.magic_pointer_engine import ReEngagementRule
            rule = ReEngagementRule()
            context = {
                "user_id": user_id,
                "user_profile": profile
            }
            initial_suggestion = rule.evaluate(context)
        
        return {
            "user_id": user_id,
            "session_id": session_id,
            "is_returning_user": not profile.is_first_time_visitor,
            "profile": profile.dict(),
            "initial_suggestion": initial_suggestion.dict() if initial_suggestion else None
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Analytics Endpoints ====================

@router.get("/engagement-metrics")
async def get_engagement_metrics(
    db: Session = Depends(get_db)
):
    """
    Get overall engagement metrics and analytics
    """
    try:
        total_users = db.query(User).count()
        total_activities = db.query(ActivityLog).count()
        
        return {
            "total_users": total_users,
            "total_activities": total_activities,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Health Check ====================

@router.get("/health")
async def health_check():
    """
    Health check endpoint
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "2.0.0"
    }
