# app/schemas/candidate.py — Candidate Request and Response Schemas
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

class CandidateBase(BaseModel):
    full_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    role_key: str
    role_display: str

class CandidateCreate(CandidateBase):
    match_score: int = 0
    status: str = "REJECTED"
    total_experience: Optional[str] = None
    education: Optional[str] = None
    skills: Optional[str] = None
    certifications: Optional[str] = None
    work_experience: Optional[str] = None
    key_strengths: Optional[str] = None
    concerns: Optional[str] = None
    selection_reason: Optional[str] = None
    rejection_reason: Optional[str] = None
    matched_must_have: List[str] = []
    matched_good_to_have: List[str] = []
    folder_path: Optional[str] = None
    resume_path: Optional[str] = None
    original_filename: Optional[str] = None
    sender_email: Optional[str] = None
    email_subject: Optional[str] = None

class CandidateStatusUpdate(BaseModel):
    status: str = Field(..., description="Target status: SELECTED, REJECTED, or UNKNOWN")
    recruiter_notes: Optional[str] = Field(None, description="Notes on why status was updated")
    notify_candidate: bool = Field(False, description="Whether to dispatch status update email")

class CandidateResponse(CandidateBase):
    id: int
    candidate_uuid: str
    match_score: int
    status: str
    total_experience: Optional[str] = None
    education: Optional[str] = None
    skills: Optional[str] = None
    certifications: Optional[str] = None
    work_experience: Optional[str] = None
    key_strengths: Optional[str] = None
    concerns: Optional[str] = None
    selection_reason: Optional[str] = None
    rejection_reason: Optional[str] = None
    matched_must_have: List[str] = []
    matched_good_to_have: List[str] = []
    folder_path: Optional[str] = None
    resume_path: Optional[str] = None
    has_resume: bool = False
    original_filename: Optional[str] = None
    sender_email: Optional[str] = None
    email_subject: Optional[str] = None
    recruiter_notes: Optional[str] = None
    status_overridden: bool = False
    overridden_by: Optional[str] = None
    processed_at: Optional[str] = None
    created_at: Optional[str] = None

    model_config = {"from_attributes": True}

class CandidateFilterParams(BaseModel):
    role_key: Optional[str] = None
    status: Optional[str] = None
    min_score: Optional[int] = None
    max_score: Optional[int] = None
    search: Optional[str] = None
    sort_by: str = "newest"  # newest, score_desc, score_asc, name_asc
    page: int = 1
    limit: int = 20
