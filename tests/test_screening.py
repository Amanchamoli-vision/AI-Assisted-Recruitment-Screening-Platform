# tests/test_screening.py — Unit Tests for Scoring & Role Detection
import pytest
from app.services.role_service import RoleService, ROLES
from app.services.screening_service import ScreeningEngine

def test_role_detection_subject_priority():
    assert RoleService.detect_role("random resume content", "Application for BSC Nursing") == "BSC_NURSING"
    assert RoleService.detect_role("random resume content", "Senior Python Software Engineer") == "TECHNICAL_STAFF"
    assert RoleService.detect_role("random resume content", "Office Clerk & Front Desk Admin") == "CLERICAL_ROLE"

def test_role_detection_content_keywords():
    tech_resume = "Skilled in Python, Django, React, SQL, Git, and Docker. Experience building microservices."
    assert RoleService.detect_role(tech_resume, "Resume") == "TECHNICAL_STAFF"

    nursing_resume = "Registered Nurse with GNM certification. 5 years experience in hospital ICU and patient care."
    assert RoleService.detect_role(nursing_resume, "Application") == "BSC_NURSING"

    clerical_resume = "Experienced in MS Office, Excel, Tally ERP, data entry, typing, and record filing."
    assert RoleService.detect_role(clerical_resume, "") == "CLERICAL_ROLE"

def test_unknown_role_detection():
    unknown_resume = "Experienced civil architect specialized in bridge structural design and concrete casting."
    assert RoleService.detect_role(unknown_resume, "Job application") == "UNKNOWN_ROLE"

def test_deterministic_scoring_bounds():
    score = ScreeningEngine.calculate_deterministic_score("empty resume", "TECHNICAL_STAFF")
    assert 0 <= score <= 100

    full_tech = """
    Software developer and software engineer with expertise in Python, Java, JavaScript,
    SQL, MySQL, PostgreSQL, Git, Linux, Docker, AWS, React, and Machine Learning.
    """
    high_score = ScreeningEngine.calculate_deterministic_score(full_tech, "TECHNICAL_STAFF")
    assert high_score >= 60

def test_selection_criteria():
    nursing_text = "Registered nurse experienced in patient care and medication administration."
    is_sel, must, good = RoleService.check_selection_criteria(nursing_text, "BSC_NURSING")
    assert is_sel is True
    assert len(must) >= 2

