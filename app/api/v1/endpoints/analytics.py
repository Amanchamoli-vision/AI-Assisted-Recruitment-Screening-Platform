# app/api/v1/endpoints/analytics.py — Analytics REST Endpoints
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.deps import get_db
from app.schemas.common import APIResponse
from app.schemas.analytics import DashboardKPIs
from app.services.analytics_service import AnalyticsService

router = APIRouter()

@router.get("/kpis", response_model=APIResponse[DashboardKPIs])
def get_dashboard_analytics(db: Session = Depends(get_db)):
    """Retrieves aggregated recruitment intelligence KPIs and score distributions."""
    kpis = AnalyticsService.get_dashboard_kpis(db)
    return APIResponse(
        success=True,
        message="Analytics KPIs calculated successfully",
        data=kpis
    )

