# app/api/v1/endpoints/system.py — System Health, Readiness, and Admin Maintenance
import os
import shutil
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.api.deps import get_db
from app.config import settings
from app.schemas.common import APIResponse
from app.services.email_service import EmailService
from app.services.migration_service import MigrationService

router = APIRouter()

@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Health check endpoint for container orchestrators and monitoring tools."""
    # Check SQLite DB
    db_ok = False
    try:
        db.execute(text("SELECT 1;"))
        db_ok = True
    except Exception:
        db_ok = False

    # Check Ollama connection
    import urllib.request
    ollama_ok = False
    try:
        req = urllib.request.Request(f"{settings.OLLAMA_HOST}/api/tags", headers={"User-Agent": "SRHU-Monitor"})
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            ollama_ok = (resp.status == 200)
    except Exception:
        ollama_ok = False

    # Check Disk Space
    total, used, free = shutil.disk_usage(os.getcwd())
    free_gb = round(free / (2**30), 2)

    return APIResponse(
        success=db_ok,
        message="System health status",
        data={
            "app_name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
            "status": "healthy" if db_ok else "degraded",
            "components": {
                "database_sqlite": "connected" if db_ok else "unreachable",
                "ollama_llm": "active" if ollama_ok else "unreachable (using deterministic fallback)",
                "free_disk_space_gb": free_gb,
            }
        }
    )

@router.post("/sync-legacy")
def trigger_legacy_sync():
    """Manual trigger to synchronize recruitment_data JSON files to SQLite."""
    synced = MigrationService.sync_legacy_records()
    return APIResponse(
        success=True,
        message=f"Sync completed. {synced} new records imported into database.",
        data={"records_synced": synced}
    )

@router.post("/test-email-connection")
def test_email():
    """Validates configured Gmail IMAP and SMTP credentials."""
    all_ok, report = EmailService.test_connection()
    return APIResponse(
        success=all_ok,
        message="Email service connection test complete",
        data={"connected": all_ok, "report": report}
    )

