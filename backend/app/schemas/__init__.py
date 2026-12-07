# Schemas package
from app.schemas.common import PaginationParams, PaginationMeta, PaginatedResponse
from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    RefreshRequest,
    UserResponse,
    UserCreate,
    UserUpdate,
    CurrentUserResponse,
)
from app.schemas.hospital import (
    HospitalBase,
    HospitalCreate,
    HospitalUpdate,
    HospitalResponse,
    InventorySummary,
)
from app.schemas.medicine import (
    MedicineBase,
    MedicineCreate,
    MedicineUpdate,
    MedicineResponse,
    MedicineListResponse,
)

__all__ = [
    "PaginationParams",
    "PaginationMeta",
    "PaginatedResponse",
    "LoginRequest",
    "TokenResponse",
    "RefreshRequest",
    "UserResponse",
    "UserCreate",
    "UserUpdate",
    "CurrentUserResponse",
    "HospitalBase",
    "HospitalCreate",
    "HospitalUpdate",
    "HospitalResponse",
    "InventorySummary",
    "MedicineBase",
    "MedicineCreate",
    "MedicineUpdate",
    "MedicineResponse",
    "MedicineListResponse",
]