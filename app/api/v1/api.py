# app/api/v1/api.py — Master API v1 Router
from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth,
    candidates,
    analytics,
    roles,
    system,
    export
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication & RBAC"])
api_router.include_router(candidates.router, prefix="/candidates", tags=["Candidate Management"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Recruitment Analytics"])
api_router.include_router(roles.router, prefix="/roles", tags=["Job Roles & Criteria"])
api_router.include_router(system.router, prefix="/system", tags=["System & Infrastructure"])
api_router.include_router(export.router, prefix="/export", tags=["Reports & Export"])

