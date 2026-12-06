# app/models/candidate.py — Candidate Relational Model
import uuid
import json
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Index
from app.core.database import Base

class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    
    # Candidate Identification
    full_name = Column(String(255), index=True, nullable=False, default="Unknown Candidate")
    email = Column(String(255), index=True, nullable=True)
    phone = Column(String(50), nullable=True)
    location = Column(String(255), nullable=True)
    
    # Professional Profile
    total_experience = Column(Text, nullable=True)
    education = Column(Text, nullable=True)
    skills = Column(Text, nullable=True)
    certifications = Column(Text, nullable=True)
    work_experience = Column(Text, nullable=True)
    
    # Assessment & Verdict
    match_score = Column(Integer, index=True, default=0)
    status = Column(String(50), index=True, nullable=False, default="REJECTED") # SELECTED, REJECTED, UNKNOWN
    role_key = Column(String(100), index=True, nullable=False) # BSC_NURSING, TECHNICAL_STAFF, etc.
    role_display = Column(String(150), nullable=False)
    
    selection_reason = Column(Text, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    key_strengths = Column(Text, nullable=True)
    concerns = Column(Text, nullable=True)
    
    # Serialized keyword validations (stored as JSON string)
    matched_must_have_json = Column(Text, nullable=True, default="[]")
    matched_good_to_have_json = Column(Text, nullable=True, default="[]")
    
    # File & Source Audit
    folder_path = Column(String(500), nullable=True)
    resume_path = Column(String(500), nullable=True)
    original_filename = Column(String(255), nullable=True)
    sender_email = Column(String(255), nullable=True)
    email_subject = Column(String(500), nullable=True)
    raw_ai_output = Column(Text, nullable=True)
    
    # Recruiter Override & Governance
    recruiter_notes = Column(Text, nullable=True)
    status_overridden = Column(Boolean, default=False)
    overridden_by = Column(String(100), nullable=True)
    
    # Timestamps
    processed_at = Column(DateTime, index=True, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Composite Indexes for high-speed queries
    __table_args__ = (
        Index("idx_candidate_role_status", "role_key", "status"),
        Index("idx_candidate_score_status", "match_score", "status"),
        Index("idx_candidate_name_email", "full_name", "email"),
    )

    @property
    def matched_must_have(self):
        try:
            return json.loads(self.matched_must_have_json) if self.matched_must_have_json else []
        except Exception:
            return []

    @matched_must_have.setter
    def matched_must_have(self, value):
        self.matched_must_have_json = json.dumps(value if isinstance(value, list) else [])

    @property
    def matched_good_to_have(self):
        try:
            return json.loads(self.matched_good_to_have_json) if self.matched_good_to_have_json else []
        except Exception:
            return []

    @matched_good_to_have.setter
    def matched_good_to_have(self, value):
        self.matched_good_to_have_json = json.dumps(value if isinstance(value, list) else [])

    def to_dict(self):
        """Converts model to dictionary for seamless API and backward compatibility."""
        return {
            "id": self.id,
            "candidate_uuid": self.candidate_uuid,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "location": self.location,
            "total_experience": self.total_experience,
            "education": self.education,
            "skills": self.skills,
            "certifications": self.certifications,
            "work_experience": self.work_experience,
            "match_score": str(self.match_score),
            "status": self.status,
            "role_key": self.role_key,
            "role_display": self.role_display,
            "selection_reason": self.selection_reason,
            "rejection_reason": self.rejection_reason,
            "key_strengths": self.key_strengths,
            "concerns": self.concerns,
            "matched_must_have": self.matched_must_have,
            "matched_good_to_have": self.matched_good_to_have,
            "folder_path": self.folder_path,
            "resume_path": self.resume_path,
            "original_filename": self.original_filename,
            "sender_email": self.sender_email,
            "email_subject": self.email_subject,
            "recruiter_notes": self.recruiter_notes,
            "status_overridden": self.status_overridden,
            "overridden_by": self.overridden_by,
            "processed_at": self.processed_at.isoformat() if self.processed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

