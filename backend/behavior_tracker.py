"""
Behavior Tracking System
Tracks user activities and stores them in database for analysis
"""
import json
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from backend.database import ActivityLog, User
from backend.magic_pointer_models import (
    ActivityEventRequest, UserBehaviorProfile, PageType, ProductType
)


class BehaviorTracker:
    """Handles activity tracking and user behavior recording"""
    
    @staticmethod
    def log_activity(db: Session, activity: ActivityEventRequest) -> dict:
        """
        Log a user activity event
        """
        try:
            # Ensure user exists
            user = db.query(User).filter(User.user_id == activity.user_id).first()
            if not user:
                user = User(
                    user_id=activity.user_id,
                    first_visit_date=datetime.utcnow()
                )
                db.add(user)
                db.commit()
            
            # Create activity log entry
            activity_log = ActivityLog(
                user_id=activity.user_id,
                session_id=activity.session_id,
                event_type=activity.event_type.value,
                page=activity.page.value,
                product_type=activity.product_type.value if activity.product_type else None,
                timestamp=activity.timestamp,
                duration=activity.duration,
                metadata=json.dumps(activity.metadata.dict() if activity.metadata else {})
            )
            db.add(activity_log)
            db.commit()
            
            return {
                "status": "logged",
                "activity_id": activity_log.id,
                "timestamp": activity_log.timestamp
            }
        except Exception as e:
            db.rollback()
            return {"status": "error", "message": str(e)}
    
    @staticmethod
    def get_user_profile(db: Session, user_id: str) -> UserBehaviorProfile:
        """
        Build user behavior profile from activity logs
        """
        activities = db.query(ActivityLog).filter(
            ActivityLog.user_id == user_id
        ).all()
        
        if not activities:
            return UserBehaviorProfile(user_id=user_id)
        
        # Calculate metrics
        unique_pages = set(a.page for a in activities)
        unique_products = set(a.product_type for a in activities if a.product_type)
        
        # Get total session duration
        total_duration = sum(a.duration or 0 for a in activities)
        
        # Get most viewed product
        product_counts = {}
        for a in activities:
            if a.product_type:
                product_counts[a.product_type] = product_counts.get(a.product_type, 0) + 1
        most_viewed = max(product_counts, key=product_counts.get) if product_counts else None
        
        # Calculate engagement score (0-100)
        engagement_factors = {
            "page_visits": len(unique_pages) * 10,
            "product_exploration": len(unique_products) * 15,
            "session_duration": min(total_duration / 60, 100),  # 0-100 based on minutes
            "recent_activity": 20 if activities[-1].timestamp > datetime.utcnow() - timedelta(days=7) else 0
        }
        engagement_score = min(sum(engagement_factors.values()), 100)
        
        # Infer banking needs from navigation
        banking_needs = []
        if "loans" in unique_pages:
            banking_needs.append("Loan_Interested")
        if "cards" in unique_pages:
            banking_needs.append("Credit_Card_Interested")
        if "investments" in unique_pages:
            banking_needs.append("Investment_Interested")
        
        # Get last activity timestamp
        last_activity = activities[-1].timestamp if activities else None
        days_since_last = None
        if last_activity:
            days_since_last = (datetime.utcnow() - last_activity).days
        
        return UserBehaviorProfile(
            user_id=user_id,
            total_sessions=len(set(a.session_id for a in activities)),
            total_session_duration=total_duration,
            pages_visited=[PageType(p) for p in unique_pages],
            products_explored=[ProductType(p) for p in unique_products if p],
            most_viewed_product=ProductType(most_viewed) if most_viewed else None,
            last_activity_timestamp=last_activity,
            engagement_score=engagement_score,
            banking_needs=banking_needs,
            is_first_time_visitor=len(unique_pages) <= 1,
            days_since_last_visit=days_since_last,
            average_session_duration=total_duration // max(len(set(a.session_id for a in activities)), 1),
            preferred_products=[ProductType(p) for p in unique_products if p][:3]
        )
    
    @staticmethod
    def get_session_activities(db: Session, session_id: str) -> List[ActivityEventRequest]:
        """
        Get all activities from a specific session
        """
        activities = db.query(ActivityLog).filter(
            ActivityLog.session_id == session_id
        ).order_by(ActivityLog.timestamp).all()
        
        return [
            ActivityEventRequest(
                user_id=a.user_id,
                session_id=a.session_id,
                event_type=a.event_type,
                page=a.page,
                product_type=a.product_type,
                timestamp=a.timestamp,
                duration=a.duration,
                metadata=json.loads(a.metadata) if a.metadata else None
            )
            for a in activities
        ]
    
    @staticmethod
    def get_page_statistics(db: Session, user_id: str, page: PageType) -> Dict[str, Any]:
        """
        Get statistics for a specific page for a user
        """
        activities = db.query(ActivityLog).filter(
            ActivityLog.user_id == user_id,
            ActivityLog.page == page.value
        ).all()
        
        if not activities:
            return {"page": page.value, "visits": 0, "total_time": 0}
        
        total_time = sum(a.duration or 0 for a in activities)
        
        return {
            "page": page.value,
            "visits": len(activities),
            "total_time": total_time,
            "average_duration": total_time // len(activities) if activities else 0,
            "last_visit": activities[-1].timestamp,
            "product_interactions": len([a for a in activities if a.event_type == "button_click"])
        }
    
    @staticmethod
    def get_product_interaction_sequence(
        db: Session, user_id: str, session_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get the sequence of product interactions (like a user journey map)
        """
        query = db.query(ActivityLog).filter(ActivityLog.user_id == user_id)
        
        if session_id:
            query = query.filter(ActivityLog.session_id == session_id)
        
        activities = query.order_by(ActivityLog.timestamp).all()
        
        sequence = []
        for a in activities:
            if a.event_type in ["page_visit", "button_click", "link_click"]:
                sequence.append({
                    "timestamp": a.timestamp,
                    "event_type": a.event_type,
                    "page": a.page,
                    "product": a.product_type,
                    "metadata": json.loads(a.metadata) if a.metadata else None
                })
        
        return sequence


class PageContextAnalyzer:
    """Analyzes page context and understands what user is looking at"""
    
    PAGE_DESCRIPTIONS = {
        "home": {
            "name": "Home Page",
            "description": "Welcome page with bank overview and featured products",
            "typical_products": ["savings_account", "credit_card"]
        },
        "loans": {
            "name": "Loans",
            "description": "Browse and compare different loan products",
            "typical_products": ["home_loan", "personal_loan", "auto_loan"]
        },
        "cards": {
            "name": "Credit Cards",
            "description": "Explore credit card options with different benefits",
            "typical_products": ["credit_card"]
        },
        "investments": {
            "name": "Investments",
            "description": "Investment products and opportunities",
            "typical_products": ["investment_product"]
        },
        "support": {
            "name": "Customer Support",
            "description": "Help center and support resources",
            "typical_products": []
        },
        "account": {
            "name": "Account Management",
            "description": "User account and profile management",
            "typical_products": []
        }
    }
    
    @staticmethod
    def get_page_context(page: PageType, product_type: Optional[ProductType] = None) -> Dict[str, Any]:
        """
        Get context information about the current page
        """
        page_info = PageContextAnalyzer.PAGE_DESCRIPTIONS.get(
            page.value,
            {"name": page.value, "description": "", "typical_products": []}
        )
        
        context = {
            "page": page.value,
            "page_name": page_info["name"],
            "description": page_info["description"],
            "typical_products": page_info["typical_products"],
            "current_product": product_type.value if product_type else None
        }
        
        return context
    
    @staticmethod
    def understand_user_intent(
        db: Session,
        user_id: str,
        current_page: PageType,
        session_activities: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Understand what user is trying to accomplish
        """
        # Look at recent activity pattern
        intent_signals = {
            "exploring_products": False,
            "comparing_options": False,
            "ready_to_apply": False,
            "seeking_help": False,
            "learning": False,
            "high_engagement": False
        }
        
        # Analyze activity sequence
        if len(session_activities) > 3:
            intent_signals["exploring_products"] = True
        
        # Check for comparison behavior
        button_clicks = [a for a in session_activities if a.get("event_type") == "button_click"]
        if len(button_clicks) >= 2:
            intent_signals["comparing_options"] = True
        
        # Check for application intent
        action_keywords = ["apply", "eligibility", "documents", "process"]
        for activity in session_activities:
            metadata = activity.get("metadata", {})
            button_name = metadata.get("button_name", "").lower()
            if any(keyword in button_name for keyword in action_keywords):
                intent_signals["ready_to_apply"] = True
        
        # Check for support seeking
        if current_page == PageType.SUPPORT:
            intent_signals["seeking_help"] = True
        
        # Check if high engagement
        total_events = len(session_activities)
        if total_events >= 5:
            intent_signals["high_engagement"] = True
        
        return intent_signals
