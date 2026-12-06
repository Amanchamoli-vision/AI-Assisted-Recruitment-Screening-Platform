# tests/test_database.py — Unit Tests for Database Repository & CRUD
import pytest
from app.core.database import SessionLocal, init_db
from app.models.candidate import Candidate
from app.repositories.candidate_repo import CandidateRepository
from app.schemas.candidate import CandidateFilterParams

@pytest.fixture(scope="module")
def db_session():
    init_db()
    db = SessionLocal()
    yield db
    db.close()

def test_candidate_repository_crud(db_session):
    repo = CandidateRepository(db_session)
    
    # Create test candidate
    test_data = {
        "full_name": "Test Integration Candidate",
        "email": "test.integration@srhu.edu.in",
        "phone": "+91 9876543210",
        "location": "Dehradun",
        "role_key": "TECHNICAL_STAFF",
        "role_display": "Technical Staff",
        "status": "SELECTED",
        "match_score": 88,
        "skills": "Python, SQL, FastAPI",
        "matched_must_have": ["developer", "software engineer"],
        "matched_good_to_have": ["docker", "fastapi"]
    }
    
    candidate = repo.create(test_data)
    assert candidate.id is not None
    assert candidate.candidate_uuid is not None
    assert candidate.full_name == "Test Integration Candidate"
    assert candidate.matched_must_have == ["developer", "software engineer"]

    # Filter & Search
    params = CandidateFilterParams(search="Integration", page=1, limit=10)
    results, count = repo.get_filtered(params)
    assert count >= 1
    assert any(c.email == "test.integration@srhu.edu.in" for c in results)

    # Status update
    updated = repo.update_status(candidate, "REJECTED", "Overridden during automated test")
    assert updated.status == "REJECTED"
    assert updated.status_overridden is True

