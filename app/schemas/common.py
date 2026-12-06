# app/schemas/common.py — Standard API Response Envelope & Pagination Schemas
from typing import Generic, TypeVar, Optional, Any, Dict
from pydantic import BaseModel, Field

T = TypeVar("T")

class PaginationMeta(BaseModel):
    total: int = Field(..., description="Total items matching filter")
    page: int = Field(1, description="Current page number")
    limit: int = Field(20, description="Items per page")
    total_pages: int = Field(1, description="Total pages available")

class APIResponse(BaseModel, Generic[T]):
    """Standardized API response contract matching enterprise guidelines."""
    success: bool = True
    message: str = "Request completed successfully"
    data: Optional[T] = None
    meta: Optional[Dict[str, Any]] = None

class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    error_code: Optional[str] = None
    details: Optional[Any] = None

