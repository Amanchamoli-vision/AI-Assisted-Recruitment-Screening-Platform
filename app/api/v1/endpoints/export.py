# app/api/v1/endpoints/export.py — Reporting & Data Export Endpoints
from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.api.deps import get_db
from app.schemas.candidate import CandidateFilterParams
from app.repositories.candidate_repo import CandidateRepository
from app.services.candidate_service import CandidateService

router = APIRouter()

@router.get("/csv")
def export_candidates_csv(
    role: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    min_score: Optional[int] = Query(None),
    max_score: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Generates and downloads a standardized CSV file for filtered candidates."""
    repo = CandidateRepository(db)
    params = CandidateFilterParams(
        role_key=role,
        status=status,
        min_score=min_score,
        max_score=max_score,
        search=search,
        page=1,
        limit=10000 # Export all matching
    )
    candidates, _ = repo.get_filtered(params)
    service = CandidateService(db)
    csv_data = service.export_candidates_csv(candidates)

    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=candidates_export.csv"}
    )

