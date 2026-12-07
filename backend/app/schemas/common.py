from typing import Generic, TypeVar, Optional, List, Any
from pydantic import BaseModel, Field
from datetime import datetime


T = TypeVar("T")


class PaginationParams(BaseModel):
    page: int = Field(1, ge=1, description="Page number")
    size: int = Field(20, ge=1, le=100, description="Page size")


class PaginatedResponse(BaseModel, Generic[T]):
    data: List[T]
    meta: "PaginationMeta"


class PaginationMeta(BaseModel):
    page: int
    size: int
    total: int
    pages: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ErrorResponse(BaseModel):
    error: str
    message: str
    details: dict = Field(default_factory=dict)
    meta: "ErrorMeta"


class ErrorMeta(BaseModel):
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    request_id: Optional[str] = None


class SuccessResponse(BaseModel, Generic[T]):
    data: T
    meta: "SuccessMeta"


class SuccessMeta(BaseModel):
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# Update forward references
PaginatedResponse.model_rebuild()
ErrorResponse.model_rebuild()
SuccessResponse.model_rebuild()