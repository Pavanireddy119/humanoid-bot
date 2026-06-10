"""
Magic Pointer Suggestion Engine
Intelligent rules engine that decides when and what suggestions to show
"""
import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from backend.database import User, ActivityLog
from backend.magic_pointer_models import (
    SuggestionResponse, SuggestionContent, ActionButton, SuggestionType,
    PageType, ProductType, UserBehaviorProfile
)


class SuggestionRule:
    """Base class for suggestion rules"""
    
    def __init__(self, rule_id: str, name: str, suggestion_type: SuggestionType):
        self.rule_id = rule_id
        self.name = name
        self.suggestion_type = suggestion_type
    
    def evaluate(self, context: Dict[str, Any]) -> Optional[SuggestionResponse]:
        """Evaluate if this rule should trigger a suggestion"""
        raise NotImplementedError


class ExtendedPageViewingRule(SuggestionRule):
    """Trigger suggestion when user spends significant time on a product page"""
    
    def __init__(self):
        super().__init__(
            "extended_page_viewing",
            "Extended Page Viewing",
            SuggestionType.HELP_OFFER
        )
    
    def evaluate(self, context: Dict[str, Any]) -> Optional[SuggestionResponse]:
        """Check if user has been on page > 15 seconds"""
        
        time_on_page = context.get("time_on_page", 0)
        page = context.get("current_page")
        product = context.get("product_type")
        
        # Only trigger on product pages with enough time
        if time_on_page < 15:
            return None
        
        # Already shown a suggestion in this session?
        if context.get("recent_suggestions_shown"):
            return None
        
        # Don't trigger on home page or support
        if page in [PageType.HOME, PageType.SUPPORT]:
            return None
        
        # Build suggestion based on page type
        suggestions_map = {
            PageType.LOANS: {
                "title": "💡 Need Help with Loans?",
                "description": "I noticed you're exploring loan options. I can help with eligibility checks, EMI calculations, or required documents.",
                "actions": [
                    ActionButton(label="Check Eligibility", action_id="check_eligibility"),
                    ActionButton(label="EMI Calculator", action_id="show_emi_calc"),
                    ActionButton(label="Documents", action_id="show_documents"),
                    ActionButton(label="Not Now", action_id="dismiss")
                ]
            },
            PageType.CARDS: {
                "title": "💳 Credit Card Assistance",
                "description": "Looking for a credit card? I can help you compare options and find the best rewards for your lifestyle.",
                "actions": [
                    ActionButton(label="Compare Cards", action_id="compare_cards"),
                    ActionButton(label="View Rewards", action_id="show_rewards"),
                    ActionButton(label="Apply Now", action_id="apply_card"),
                    ActionButton(label="Maybe Later", action_id="dismiss")
                ]
            },
            PageType.INVESTMENTS: {
                "title": "📈 Investment Guidance",
                "description": "Exploring investments? I can guide you through different products and help you make informed decisions.",
                "actions": [
                    ActionButton(label="Investment Guide", action_id="show_guide"),
                    ActionButton(label="Compare Products", action_id="compare_investments"),
                    ActionButton(label="Risk Assessment", action_id="risk_assessment"),
                    ActionButton(label="Skip", action_id="dismiss")
                ]
            }
        }
        
        suggestion_data = suggestions_map.get(page)
        if not suggestion_data:
            return None
        
        content = SuggestionContent(
            title=suggestion_data["title"],
            description=suggestion_data["description"],
            emoji="💡",
            actions=suggestion_data["actions"],
            urgency_level=1
        )
        
        return SuggestionResponse(
            suggestion_id=str(uuid.uuid4()),
            user_id=context.get("user_id"),
            type=self.suggestion_type,
            content=content,
            confidence_score=0.85 + (min(time_on_page, 60) / 100),  # Increases with time
            triggered_by=self.rule_id,
            expires_in_seconds=300,
            show_animation="slide-up"
        )


class ActionClickRule(SuggestionRule):
    """Trigger suggestion when user clicks a call-to-action button"""
    
    def __init__(self):
        super().__init__(
            "action_click",
            "Action Click Help",
            SuggestionType.DOCUMENT_HELP
        )
    
    def evaluate(self, context: Dict[str, Any]) -> Optional[SuggestionResponse]:
        """Check if user clicked important CTA"""
        
        last_activity = context.get("last_activity")
        if not last_activity or last_activity.get("event_type") != "button_click":
            return None
        
        button_name = last_activity.get("metadata", {}).get("button_name", "").lower()
        
        # Keywords that indicate user is about to apply
        action_keywords = ["apply", "open account", "start application"]
        triggered_action = None
        for keyword in action_keywords:
            if keyword in button_name:
                triggered_action = keyword
                break
        
        if not triggered_action:
            return None
        
        # Suggestions for different actions
        actions_map = {
            "apply": [
                ActionButton(label="Required Documents", action_id="show_documents"),
                ActionButton(label="Process Guide", action_id="show_process"),
                ActionButton(label="Chat with ADYA", action_id="open_chat"),
                ActionButton(label="Continue", action_id="dismiss")
            ],
            "open account": [
                ActionButton(label="KYC Guide", action_id="kyc_guide"),
                ActionButton(label="Documents Needed", action_id="show_documents"),
                ActionButton(label="Video Tutorial", action_id="video_tutorial"),
                ActionButton(label="Proceed", action_id="dismiss")
            ],
            "start application": [
                ActionButton(label="Help & Support", action_id="open_chat"),
                ActionButton(label="FAQ", action_id="show_faq"),
                ActionButton(label="Requirements", action_id="show_documents"),
                ActionButton(label="I'm Ready", action_id="dismiss")
            ]
        }
        
        actions = actions_map.get(triggered_action, actions_map["apply"])
        
        content = SuggestionContent(
            title="📋 Need Help with This?",
            description=f"I can guide you through the {triggered_action} process. Here are some resources.",
            emoji="📋",
            actions=actions,
            urgency_level=2  # High urgency
        )
        
        return SuggestionResponse(
            suggestion_id=str(uuid.uuid4()),
            user_id=context.get("user_id"),
            type=self.suggestion_type,
            content=content,
            confidence_score=0.92,
            triggered_by=self.rule_id,
            expires_in_seconds=600,
            show_animation="pop-in"
        )


class PersonalizedRecommendationRule(SuggestionRule):
    """Trigger personalized product recommendations based on behavior"""
    
    def __init__(self):
        super().__init__(
            "personalized_recommendation",
            "Personalized Recommendation",
            SuggestionType.PRODUCT_RECOMMENDATION
        )
    
    def evaluate(self, context: Dict[str, Any]) -> Optional[SuggestionResponse]:
        """Generate recommendation based on user profile"""
        
        profile: UserBehaviorProfile = context.get("user_profile")
        if not profile or not profile.banking_needs:
            return None
        
        # Don't show if already shown multiple recommendations
        suggestions_shown = context.get("recent_suggestions_shown", [])
        if len(suggestions_shown) >= 2:
            return None
        
        # Generate recommendation based on user profile
        recommendations = []
        
        if "Loan_Interested" in profile.banking_needs:
            recommendations.append(
                ActionButton(label="Pre-approved Home Loan", action_id="view_home_loan")
            )
        
        if "Credit_Card_Interested" in profile.banking_needs:
            recommendations.append(
                ActionButton(label="Premium Credit Card", action_id="view_credit_card")
            )
        
        if "Investment_Interested" in profile.banking_needs:
            recommendations.append(
                ActionButton(label="Investment Portfolio", action_id="view_investments")
            )
        
        if not recommendations:
            return None
        
        # Add default actions
        recommendations.extend([
            ActionButton(label="Learn More", action_id="learn_more"),
            ActionButton(label="Maybe Later", action_id="dismiss")
        ])
        
        content = SuggestionContent(
            title="🎯 Personalized for You",
            description="Based on your banking interests, I've found some products that might be perfect for you.",
            emoji="🎯",
            actions=recommendations,
            urgency_level=0
        )
        
        return SuggestionResponse(
            suggestion_id=str(uuid.uuid4()),
            user_id=context.get("user_id"),
            type=self.suggestion_type,
            content=content,
            confidence_score=0.78,
            triggered_by=self.rule_id,
            expires_in_seconds=600,
            show_animation="fade-in"
        )


class ReEngagementRule(SuggestionRule):
    """Trigger re-engagement for returning users"""
    
    def __init__(self):
        super().__init__(
            "re_engagement",
            "Re-engagement Offer",
            SuggestionType.RE_ENGAGEMENT
        )
    
    def evaluate(self, context: Dict[str, Any]) -> Optional[SuggestionResponse]:
        """Check if this is a returning user that hasn't visited in a while"""
        
        profile: UserBehaviorProfile = context.get("user_profile")
        if not profile:
            return None
        
        # Only show for returning users
        if profile.is_first_time_visitor:
            return None
        
        # Check if they're visiting after a gap
        days_since = profile.days_since_last_visit or 0
        if days_since < 7:
            return None
        
        welcome_message = "Welcome back! 👋"
        description = f"It's been {days_since} days since your last visit."
        
        if days_since > 30:
            description = "We've missed you! Let me show you what's new."
            content_title = "💌 Welcome Back!"
        else:
            content_title = "👋 Welcome Back!"
        
        content = SuggestionContent(
            title=content_title,
            description=description,
            emoji="💌" if days_since > 30 else "👋",
            actions=[
                ActionButton(label="What's New", action_id="show_new_products"),
                ActionButton(label="My Status", action_id="check_status"),
                ActionButton(label="Thanks", action_id="dismiss")
            ],
            urgency_level=0
        )
        
        return SuggestionResponse(
            suggestion_id=str(uuid.uuid4()),
            user_id=context.get("user_id"),
            type=self.suggestion_type,
            content=content,
            confidence_score=0.8,
            triggered_by=self.rule_id,
            expires_in_seconds=300,
            show_animation="slide-down"
        )


class MultiProductExplorationRule(SuggestionRule):
    """Trigger when user explores multiple products (likely comparing)"""
    
    def __init__(self):
        super().__init__(
            "multi_product_exploration",
            "Multi-Product Exploration",
            SuggestionType.PERSONALIZED_INSIGHT
        )
    
    def evaluate(self, context: Dict[str, Any]) -> Optional[SuggestionResponse]:
        """Check if user is actively comparing multiple products"""
        
        session_activities = context.get("session_activities", [])
        
        # Count unique products in this session
        products_viewed = set()
        for activity in session_activities:
            if activity.get("product"):
                products_viewed.add(activity.get("product"))
        
        # Need at least 2 different products to compare
        if len(products_viewed) < 2:
            return None
        
        content = SuggestionContent(
            title="🔄 Comparing Options?",
            description="I can help you understand the differences and find the best fit for your needs.",
            emoji="🔄",
            actions=[
                ActionButton(label="Quick Comparison", action_id="show_comparison"),
                ActionButton(label="Chat with Advisor", action_id="open_chat"),
                ActionButton(label="Continue Browsing", action_id="dismiss")
            ],
            urgency_level=0
        )
        
        return SuggestionResponse(
            suggestion_id=str(uuid.uuid4()),
            user_id=context.get("user_id"),
            type=self.suggestion_type,
            content=content,
            confidence_score=0.75,
            triggered_by=self.rule_id,
            expires_in_seconds=300,
            show_animation="slide-up"
        )


class MagicPointerEngine:
    """Main suggestion engine that coordinates all rules"""
    
    def __init__(self):
        self.rules: List[SuggestionRule] = [
            ExtendedPageViewingRule(),
            ActionClickRule(),
            PersonalizedRecommendationRule(),
            ReEngagementRule(),
            MultiProductExplorationRule(),
        ]
    
    def generate_suggestion(
        self,
        db: Session,
        user_id: str,
        session_id: str,
        current_page: PageType,
        product_type: Optional[ProductType] = None,
        time_on_page: int = 0,
        session_activities: Optional[List[Dict[str, Any]]] = None
    ) -> Optional[SuggestionResponse]:
        """
        Generate a suggestion based on current context
        Returns the first matching rule's suggestion
        """
        
        # Build context for rules
        from backend.behavior_tracker import BehaviorTracker
        
        user_profile = BehaviorTracker.get_user_profile(db, user_id)
        
        # Get recent activity from session
        if not session_activities:
            session_activities = []
        
        last_activity = session_activities[-1] if session_activities else None
        
        # Check what suggestions have already been shown
        recent_suggestions_shown = []  # TODO: Track from session storage
        
        context = {
            "user_id": user_id,
            "session_id": session_id,
            "current_page": current_page,
            "product_type": product_type,
            "time_on_page": time_on_page,
            "session_activities": session_activities,
            "last_activity": last_activity,
            "user_profile": user_profile,
            "recent_suggestions_shown": recent_suggestions_shown
        }
        
        # Evaluate each rule
        for rule in self.rules:
            suggestion = rule.evaluate(context)
            if suggestion:
                return suggestion
        
        return None
    
    def get_all_possible_suggestions(
        self,
        context: Dict[str, Any]
    ) -> List[SuggestionResponse]:
        """
        Get all possible suggestions (for testing/admin purposes)
        """
        suggestions = []
        for rule in self.rules:
            suggestion = rule.evaluate(context)
            if suggestion:
                suggestions.append(suggestion)
        return suggestions
