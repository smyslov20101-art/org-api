from datetime import datetime, date
from typing import List, Optional

from pydantic import BaseModel, field_validator


# ── Validators ────────────────────────────────────────────────────────────────

def validate_name(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("cannot be empty")
    if len(v) > 200:
        raise ValueError("max length is 200 characters")
    return v


# ── Department ────────────────────────────────────────────────────────────────

class DepartmentCreate(BaseModel):
    name: str
    parent_id: Optional[int] = None

    @field_validator("name")
    @classmethod
    def name_valid(cls, v: str) -> str:
        return validate_name(v)


class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    parent_id: Optional[int] = None

    @field_validator("name")
    @classmethod
    def name_valid(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return validate_name(v)
        return v


class DepartmentOut(BaseModel):
    id: int
    name: str
    parent_id: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}


class DepartmentDetail(DepartmentOut):
    employees: List["EmployeeOut"] = []
    children: List["DepartmentDetail"] = []


# ── Employee ──────────────────────────────────────────────────────────────────

class EmployeeCreate(BaseModel):
    full_name: str
    position: str
    hired_at: Optional[date] = None

    @field_validator("full_name", "position")
    @classmethod
    def field_valid(cls, v: str) -> str:
        return validate_name(v)


class EmployeeOut(BaseModel):
    id: int
    department_id: int
    full_name: str
    position: str
    hired_at: Optional[date]
    created_at: datetime

    model_config = {"from_attributes": True}


# Rebuild for self-reference
DepartmentDetail.model_rebuild()
