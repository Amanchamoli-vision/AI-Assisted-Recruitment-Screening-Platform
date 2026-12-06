# server.py — Enterprise FastAPI Production Server
import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from app.config import settings
from app.core.database import init_db
from app.core.logging import logger
from app.services.migration_service import MigrationService
from app.api.v1.api import api_router
from app.schemas.common import APIResponse

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for startup database initialization and zero-loss sync."""
    logger.info("Initializing SRHU Recruitment Intelligence Core...")
    init_db()
    
    # Auto-synchronize legacy records to SQLite
    synced = MigrationService.sync_legacy_records()
    logger.info(f"Platform ready. Synced records: {synced}")
    yield
    logger.info("Shutting down API server gracefully...")

app = FastAPI(
    title=settings.APP_NAME,
    description="Enterprise AI-Powered Candidate Screening, Ingestion, and Recruitment Analytics Platform.",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Timing & Correlation ID Middleware
@app.middleware("http")
async def add_process_time_and_correlation_id(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = f"{process_time:.4f}s"
    response.headers["X-Correlation-ID"] = correlation_id
    return response

# Centralized Exception Handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "message": "Validation Error",
            "error_code": "REQUEST_VALIDATION_FAILED",
            "details": exc.errors()
        }
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": "An internal server error occurred.",
            "error_code": "INTERNAL_SERVER_ERROR"
        }
    )

# Mount REST API
app.include_router(api_router, prefix=settings.API_PREFIX)

@app.get("/", tags=["Root"])
def root_status():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": f"{settings.API_PREFIX}/system/health",
        "api_v1": settings.API_PREFIX
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host=settings.API_HOST, port=settings.API_PORT, reload=settings.DEBUG)

