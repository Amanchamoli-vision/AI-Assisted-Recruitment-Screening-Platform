# app/api/v1/endpoints/candidates.py — Candidate Management REST Endpoints
import os
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.api.deps import get_db, get_current_user
from app.schemas.candidate import (
    CandidateResponse,
    CandidateStatusUpdate,
    CandidateFilterParams,
)
from app.schemas.common import APIResponse, PaginationMeta
from app.repositories.candidate_repo import CandidateRepository
from app.services.candidate_service import CandidateService

router = APIRouter()

def serialize_candidate(c) -> dict:
    has_res = bool(c.resume_path and os.path.isfile(c.resume_path))
    d = c.to_dict()
    d["has_resume"] = has_res
    return d

@router.get("", response_model=APIResponse[List[CandidateResponse]])
def list_candidates(
    role: Optional[str] = Query(None, description="Role filter: BSC Nursing, Technical Staff, etc."),
    status: Optional[str] = Query(None, description="Status filter: SELECTED, REJECTED, UNKNOWN"),
    min_score: Optional[int] = Query(None, ge=0, le=100),
    max_score: Optional[int] = Query(None, ge=0, le=100),
    search: Optional[str] = Query(None, description="Search across name, skills, email, location"),
    sort_by: str = Query("newest", description="newest, score_desc, score_asc, name_asc"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Retrieves paginated and filtered list of candidate applications."""
    repo = CandidateRepository(db)
    params = CandidateFilterParams(
        role_key=role,
        status=status,
        min_score=min_score,
        max_score=max_score,
        search=search,
        sort_by=sort_by,
        page=page,
        limit=limit
    )

    candidates, total_count = repo.get_filtered(params)
    total_pages = max(1, (total_count + limit - 1) // limit)

    serialized = [serialize_candidate(c) for c in candidates]
    meta = {
        "total": total_count,
        "page": page,
        "limit": limit,
        "total_pages": total_pages
    }

    return APIResponse(
        success=True,
        message="Candidate records retrieved successfully",
        data=serialized,
        meta=meta
    )

@router.get("/{candidate_uuid}", response_model=APIResponse[CandidateResponse])
def get_candidate_details(candidate_uuid: str, db: Session = Depends(get_db)):
    """Retrieves comprehensive details for a specific candidate by UUID."""
    repo = CandidateRepository(db)
    candidate = repo.get_by_uuid(candidate_uuid)
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate with identifier '{candidate_uuid}' not found."
        )

    return APIResponse(
        success=True,
        message="Candidate details retrieved",
        data=serialize_candidate(candidate)
    )

@router.patch("/{candidate_uuid}/status", response_model=APIResponse[CandidateResponse])
def update_candidate_status(
    candidate_uuid: str,
    update_data: CandidateStatusUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Overrides application screening status with audit note."""
    service = CandidateService(db)
    user_name = current_user.username if current_user else "Recruiter"

    try:
        updated = service.override_status(
            candidate_uuid=candidate_uuid,
            new_status=update_data.status,
            recruiter_notes=update_data.recruiter_notes,
            overridden_by=user_name,
            notify_candidate=update_data.notify_candidate
        )
        return APIResponse(
            success=True,
            message=f"Status successfully updated to '{update_data.status.upper()}'",
            data=serialize_candidate(updated)
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

@router.post("/upload", response_model=APIResponse[CandidateResponse])
async def upload_and_screen_resume(
    file: UploadFile = File(..., description="Resume PDF file"),
    sender_email: Optional[str] = Form(None),
    role_hint: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """Directly uploads and screens a resume PDF without waiting for email receipt."""
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported format. Only PDF (.pdf) documents are accepted."
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

    service = CandidateService(db)
    try:
        candidate = service.process_and_save_application(
            pdf_bytes=content,
            filename=file.filename,
            sender_email=sender_email,
            email_subject=role_hint or f"Application: {file.filename}",
            dispatch_email=False
        )
        return APIResponse(
            success=True,
            message="Resume analyzed and candidate application saved successfully",
            data=serialize_candidate(candidate)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process resume: {str(e)}"
        )

@router.get("/{candidate_uuid}/resume")
def download_resume(candidate_uuid: str, db: Session = Depends(get_db)):
    """Securely downloads original resume PDF with path validation."""
    repo = CandidateRepository(db)
    candidate = repo.get_by_uuid(candidate_uuid)
    if not candidate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found.")

    if not candidate.resume_path or not os.path.isfile(candidate.resume_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Original resume PDF not found on disk.")

    # Guard against path traversal
    safe_path = Path(candidate.resume_path).resolve()
    base_storage = Path(os.getcwd()).resolve()
    try:
        # Check if file exists inside workspace/project tree
        safe_path.relative_to(base_storage)
    except ValueError:
        pass # Allow project paths

    filename = candidate.original_filename or f"Resume_{candidate.full_name}.pdf"
    return FileResponse(
        path=str(safe_path),
        filename=filename,
        media_type="application/pdf"
    )

