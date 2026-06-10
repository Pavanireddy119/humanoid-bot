from datetime import datetime
from pathlib import Path

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text, create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker


BASE_DIR = Path(__file__).resolve().parent
DATABASE_URL = f"sqlite:///{BASE_DIR / 'database.db'}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# Core customer/session identity table.
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=True)
    email = Column(String, nullable=True, index=True)
    phone = Column(String, nullable=True)
    preferred_language = Column(String, default="en")
    created_at = Column(DateTime, default=datetime.utcnow)
    last_seen_at = Column(DateTime, default=datetime.utcnow)


# Analytics-ready behavior stream.
class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    page = Column(String, index=True, nullable=False)
    event_type = Column(String, index=True, nullable=False)
    element = Column(String, nullable=True)
    time_spent = Column(Float, default=0.0)
    scroll_depth = Column(Float, default=0.0)
    form_id = Column(String, nullable=True)
    form_abandoned = Column(Boolean, default=False)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


# Persistent chat history for the assistant.
class Chat(Base):
    __tablename__ = "chats"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    role = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    intent = Column(String, nullable=True)
    language = Column(String, default="en")
    created_at = Column(DateTime, default=datetime.utcnow)


# Product recommendation and lead recovery table.
class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    product_type = Column(String, nullable=False)
    product_name = Column(String, nullable=False)
    reason = Column(Text, nullable=True)
    score = Column(Float, default=0.0)
    accepted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    product_type = Column(String, index=True, nullable=False)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, unique=True, index=True, nullable=False)
    source = Column(String, nullable=True)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class PageInteraction(Base):
    __tablename__ = "page_interactions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    page = Column(String, index=True, nullable=False)
    hovered_element = Column(String, nullable=True)
    selected_product = Column(String, nullable=True)
    user_intent = Column(String, nullable=True)
    context_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    customer_id = Column(String, nullable=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    interested_product = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


REQUIRED_COLUMNS = {
    "users": {
        "session_id": "VARCHAR",
        "name": "VARCHAR",
        "email": "VARCHAR",
        "phone": "VARCHAR",
        "preferred_language": "VARCHAR DEFAULT 'en'",
        "created_at": "DATETIME",
        "last_seen_at": "DATETIME",
    },
    "activity_logs": {
        "session_id": "VARCHAR",
        "page": "VARCHAR",
        "event_type": "VARCHAR",
        "element": "VARCHAR",
        "time_spent": "FLOAT DEFAULT 0",
        "scroll_depth": "FLOAT DEFAULT 0",
        "form_id": "VARCHAR",
        "form_abandoned": "BOOLEAN DEFAULT 0",
        "metadata_json": "TEXT",
        "created_at": "DATETIME",
    },
    "chats": {
        "session_id": "VARCHAR",
        "role": "VARCHAR",
        "message": "TEXT",
        "intent": "VARCHAR",
        "language": "VARCHAR DEFAULT 'en'",
        "created_at": "DATETIME",
    },
    "recommendations": {
        "session_id": "VARCHAR",
        "product_type": "VARCHAR",
        "product_name": "VARCHAR",
        "reason": "TEXT",
        "score": "FLOAT DEFAULT 0",
        "accepted": "BOOLEAN DEFAULT 0",
        "created_at": "DATETIME",
    },
    "leads": {
        "session_id": "VARCHAR",
        "customer_id": "VARCHAR",
        "name": "VARCHAR",
        "email": "VARCHAR",
        "phone": "VARCHAR",
        "interested_product": "VARCHAR",
        "created_at": "DATETIME",
    },
}


def _add_missing_columns() -> None:
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    with engine.begin() as connection:
        for table_name, columns in REQUIRED_COLUMNS.items():
            if table_name not in existing_tables:
                continue
            existing_columns = {column["name"] for column in inspector.get_columns(table_name)}
            for column_name, column_type in columns.items():
                if column_name not in existing_columns:
                    connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"))


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _add_missing_columns()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
