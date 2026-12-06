# app/models/audit_log.py — Governance & Audit Trail Model
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Index
from app.core.database import Base

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    action = Column(String(100), nullable=False) # e.g. STATUS_OVERRIDE, RESUME_INGESTION, MANUAL_SCREENING
    entity_type = Column(String(50), default="CANDIDATE")
    entity_id = Column(String(100), nullable=True)
    performed_by = Column(String(100), default="SYSTEM")
    details = Column(Text, nullable=True)
    ip_address = Column(String(50), nullable=True)
    created_at = Column(DateTime, index=True, default=datetime.utcnow)

    __table_args__ = (
        Index("idx_audit_action_created", "action", "created_at"),
    )

