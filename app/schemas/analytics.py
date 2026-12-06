# app/schemas/analytics.py — Analytics & KPI Schemas
from typing import Dict, List, Optional, Any
from pydantic import BaseModel

class RoleAnalytics(BaseModel):
    role_key: str
    role_display: str
    total_applicants: int
    shortlisted_count: int
    rejected_count: int
    selection_rate: float
    average_score: float

class StatusBreakdown(BaseModel):
    shortlisted: int
    rejected: int
    unmatched: int

class DashboardKPIs(BaseModel):
    total_applications: int
    shortlisted_candidates: int
    rejected_candidates: int
    unmatched_roles: int
    overall_selection_rate: float
    average_match_score: float
    roles_breakdown: List[RoleAnalytics]
    status_breakdown: StatusBreakdown
    score_distribution: Dict[str, int]
    daily_applications: List[Dict[str, Any]] = []
