# app/repositories/candidate_repo.py — Database Access Layer for Candidates
from typing import Optional, List, Tuple, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, desc, asc, func
from app.models.candidate import Candidate
from app.schemas.candidate import CandidateFilterParams

class CandidateRepository:
    """Repository handling all CRUD and indexed query operations for Candidates."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, candidate_id: int) -> Optional[Candidate]:
        return self.db.query(Candidate).filter(Candidate.id == candidate_id).first()

    def get_by_uuid(self, candidate_uuid: str) -> Optional[Candidate]:
        return self.db.query(Candidate).filter(Candidate.candidate_uuid == candidate_uuid).first()

    def get_by_folder_or_email(self, folder_path: str, email: str = None) -> Optional[Candidate]:
        query = self.db.query(Candidate)
        if folder_path and email:
            return query.filter(or_(Candidate.folder_path == folder_path, Candidate.email == email)).first()
        elif folder_path:
            return query.filter(Candidate.folder_path == folder_path).first()
        elif email:
            return query.filter(Candidate.email == email).first()
        return None

    def create(self, candidate_data: Dict[str, Any]) -> Candidate:
        # Separate JSON properties
        matched_must = candidate_data.pop("matched_must_have", [])
        matched_good = candidate_data.pop("matched_good_to_have", [])
        
        # If processed_at is string, parse to datetime
        processed_at = candidate_data.get("processed_at")
        if isinstance(processed_at, str):
            try:
                candidate_data["processed_at"] = datetime.fromisoformat(processed_at)
            except Exception:
                candidate_data["processed_at"] = datetime.utcnow()

        # Ensure match_score is int
        score = candidate_data.get("match_score", 0)
        try:
            candidate_data["match_score"] = int(score)
        except Exception:
            candidate_data["match_score"] = 0

        # Create model instance
        candidate = Candidate(**candidate_data)
        candidate.matched_must_have = matched_must
        candidate.matched_good_to_have = matched_good
        
        self.db.add(candidate)
        self.db.commit()
        self.db.refresh(candidate)
        return candidate

    def update_status(self, candidate: Candidate, new_status: str, recruiter_notes: str = None, overridden_by: str = "Admin") -> Candidate:
        candidate.status = new_status
        candidate.status_overridden = True
        candidate.overridden_by = overridden_by
        if recruiter_notes:
            candidate.recruiter_notes = recruiter_notes
        candidate.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(candidate)
        return candidate

    def get_filtered(self, params: CandidateFilterParams) -> Tuple[List[Candidate], int]:
        """High performance filtered, paginated query with composite indexes."""
        query = self.db.query(Candidate)

        # Filters
        if params.role_key and params.role_key != "All Roles":
            # Match either role_key or role_display
            query = query.filter(or_(
                Candidate.role_key == params.role_key,
                Candidate.role_display == params.role_key
            ))

        if params.status and params.status != "All Status":
            query = query.filter(Candidate.status == params.status.upper())

        if params.min_score is not None:
            query = query.filter(Candidate.match_score >= params.min_score)

        if params.max_score is not None:
            query = query.filter(Candidate.match_score <= params.max_score)

        if params.search:
            search_term = f"%{params.search.strip()}%"
            query = query.filter(or_(
                Candidate.full_name.ilike(search_term),
                Candidate.email.ilike(search_term),
                Candidate.skills.ilike(search_term),
                Candidate.location.ilike(search_term),
                Candidate.education.ilike(search_term),
            ))

        total_count = query.count()

        # Sorting
        if params.sort_by == "score_desc":
            query = query.order_by(desc(Candidate.match_score))
        elif params.sort_by == "score_asc":
            query = query.order_by(asc(Candidate.match_score))
        elif params.sort_by == "name_asc":
            query = query.order_by(asc(Candidate.full_name))
        else: # Default: newest
            query = query.order_by(desc(Candidate.processed_at))

        # Pagination
        offset = (params.page - 1) * params.limit
        results = query.offset(offset).limit(params.limit).all()

        return results, total_count

    def get_all(self) -> List[Candidate]:
        return self.db.query(Candidate).order_by(desc(Candidate.processed_at)).all()

