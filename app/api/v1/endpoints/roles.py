# app/api/v1/endpoints/roles.py — Job Roles and Qualifications Catalog
from typing import Dict, Any, List
from fastapi import APIRouter
from app.schemas.common import APIResponse
from app.services.role_service import ROLES

router = APIRouter()

@router.get("", response_model=APIResponse[Dict[str, Any]])
def list_roles():
    """Returns active job role catalog with keywords, criteria, and qualifications."""
    clean_roles = {}
    for key, val in ROLES.items():
        if key != "UNKNOWN_ROLE":
            clean_roles[key] = {
                "role_key": key,
                "display_name": val["display_name"],
                "required_skills": val["required_skills"],
                "preferred_skills": val["preferred_skills"],
                "required_education": val["required_education"],
                "must_have_keywords": val["selection_criteria"]["must_have"],
                "good_to_have_keywords": val["selection_criteria"]["good_to_have"],
            }
    return APIResponse(
        success=True,
        message="Active role requirements catalog retrieved",
        data=clean_roles
    )

