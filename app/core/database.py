# app/core/database.py — Thread-safe SQLAlchemy Engine & Session Factory
import sqlite3
from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from app.config import settings

# Configure SQLite engine with check_same_thread=False for async/threaded FastAPI
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True
)

# Enable WAL mode and foreign keys for SQLite
if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        if isinstance(dbapi_connection, sqlite3.Connection):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA synchronous=NORMAL;")
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db() -> Generator[Session, None, None]:
    """Dependency injection generator yielding an isolated database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initializes schema and runs essential seeding."""
    # Import models here to register them with Base.metadata
    from app.models.candidate import Candidate
    from app.models.user import User
    from app.models.audit_log import AuditLog
    from app.core.security import get_password_hash
    
    Base.metadata.create_all(bind=engine)
    
    # Seed default admin user if not exists
    db = SessionLocal()
    try:
        existing_admin = db.query(User).filter(User.username == settings.DEFAULT_ADMIN_USERNAME).first()
        if not existing_admin:
            admin_user = User(
                username=settings.DEFAULT_ADMIN_USERNAME,
                email=settings.EMAIL if settings.EMAIL else "admin@srhu.edu.in",
                hashed_password=get_password_hash(settings.DEFAULT_ADMIN_PASSWORD),
                full_name="SRHU System Administrator",
                role="ADMIN",
                is_active=True
            )
            db.add(admin_user)
            db.commit()
    finally:
        db.close()

