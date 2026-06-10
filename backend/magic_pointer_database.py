"""
Enhanced Database Schema for Magic Pointer System
SQLAlchemy models for tracking activities, suggestions, and user data
"""

import json
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, JSON, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import os

# Database Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./magic_pointer.db")

# Create engine
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ==================== Models ====================

class User(Base):
    """User account and profile information"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, unique=True, index=True, nullable=False)
    first_visit_date = Column(DateTime, default=datetime.utcnow)
    last_visit_date = Column(DateTime, nullable=True)
    email = Column(String, nullable=True, unique=True)
    phone = Column(String, nullable=True)
    name = Column(String, nullable=True)
    engagement_score = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    activities = relationship("ActivityLog", back_populates="user")
    suggestions = relationship("Suggestion", back_populates="user")
    chats = relationship("Chat", back_populates="user")
    leads = relationship("Lead", back_populates="user")
    
    def __repr__(self):
        return f"<User {self.user_id}>"


class ActivityLog(Base):
    """User activity tracking"""
    __tablename__ = "activity_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.user_id"), index=True)
    session_id = Column(String, index=True)
    event_type = Column(String, index=True)  # page_visit, button_click, scroll, time_spent, etc.
    page = Column(String, index=True)  # home, loans, cards, etc.
    product_type = Column(String, nullable=True)  # home_loan, credit_card, etc.
    timestamp = Column(DateTime, index=True, default=datetime.utcnow)
    duration = Column(Integer, nullable=True)  # Duration in seconds
    metadata = Column(JSON, nullable=True)  # Additional context
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="activities")
    
    def __repr__(self):
        return f"<ActivityLog {self.event_type} by {self.user_id}>"


class Suggestion(Base):
    """Suggestions shown to users"""
    __tablename__ = "suggestions"
    
    id = Column(Integer, primary_key=True, index=True)
    suggestion_id = Column(String, unique=True, index=True)
    user_id = Column(String, ForeignKey("users.user_id"), index=True)
    session_id = Column(String, nullable=True)
    suggestion_type = Column(String, index=True)  # help_offer, product_recommendation, etc.
    content = Column(JSON)  # Suggestion content (title, description, actions)
    confidence_score = Column(Float)  # 0-1 confidence
    triggered_by = Column(String)  # Rule that triggered the suggestion
    shown_at = Column(DateTime, nullable=True)
    user_action = Column(String, nullable=True)  # clicked, dismissed, ignored
    action_timestamp = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="suggestions")
    
    def __repr__(self):
        return f"<Suggestion {self.suggestion_id} for {self.user_id}>"


class Chat(Base):
    """Chat messages and conversation history"""
    __tablename__ = "chats"
    
    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(String, unique=True, index=True)
    user_id = Column(String, ForeignKey("users.user_id"), index=True)
    session_id = Column(String, index=True)
    message = Column(Text)
    response = Column(Text)
    role = Column(String)  # user, assistant
    sources = Column(JSON, nullable=True)  # Referenced documents
    confidence = Column(Float, nullable=True)  # Response confidence
    message_timestamp = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="chats")
    
    def __repr__(self):
        return f"<Chat {self.chat_id}>"


class Lead(Base):
    """Lead capture from suggestions"""
    __tablename__ = "leads"
    
    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(String, unique=True, index=True)
    user_id = Column(String, ForeignKey("users.user_id"), index=True, nullable=True)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    name = Column(String, nullable=True)
    interested_product = Column(String)  # home_loan, credit_card, etc.
    source = Column(String)  # suggestion, chat, direct, etc.
    status = Column(String, default="new")  # new, contacted, converted, rejected
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="leads")
    
    def __repr__(self):
        return f"<Lead {self.lead_id}>"


class Recommendation(Base):
    """Personalized recommendations"""
    __tablename__ = "recommendations"
    
    id = Column(Integer, primary_key=True, index=True)
    recommendation_id = Column(String, unique=True, index=True)
    user_id = Column(String, ForeignKey("users.user_id"), index=True)
    product_type = Column(String)
    product_name = Column(String)
    reason = Column(Text)
    confidence = Column(Float)
    features = Column(JSON)
    clicked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<Recommendation {self.recommendation_id}>"


class BehaviorPattern(Base):
    """Learned user behavior patterns"""
    __tablename__ = "behavior_patterns"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.user_id"), index=True, unique=True)
    pages_visited = Column(JSON)  # List of pages
    products_explored = Column(JSON)  # List of products
    most_viewed_product = Column(String, nullable=True)
    average_session_duration = Column(Integer)  # seconds
    total_sessions = Column(Integer, default=0)
    banking_needs = Column(JSON)  # Inferred needs
    engagement_score = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<BehaviorPattern for {self.user_id}>"


# ==================== Database Initialization ====================

def init_db():
    """Initialize database and create tables"""
    Base.metadata.create_all(bind=engine)
    print("✅ Database initialized successfully")


def get_db():
    """Dependency for database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==================== Database Utilities ====================

def drop_all_tables():
    """Drop all tables (use with caution!)"""
    Base.metadata.drop_all(bind=engine)
    print("⚠️  All tables dropped")


def reset_database():
    """Reset database to initial state"""
    drop_all_tables()
    init_db()
    print("🔄 Database reset complete")


# Create session for direct use
SessionLocal = sessionmaker(bind=engine)
