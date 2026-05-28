from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/departments", tags=["departments"])


@router.post("/", response_model=schemas.DepartmentOut, status_code=201)
def create_department(
    data: schemas.DepartmentCreate,
    db: Session = Depends(get_db),
):
    return crud.create_department(db, data)


@router.get("/{dept_id}", response_model=schemas.DepartmentDetail)
def get_department(
    dept_id: int,
    depth: Annotated[int, Query(ge=1, le=5)] = 1,
    include_employees: bool = True,
    sort_by: Annotated[str, Query(pattern="^(created_at|full_name)$")] = "created_at",
    db: Session = Depends(get_db),
):
    return crud.get_department_detail(db, dept_id, depth, include_employees, sort_by)


@router.patch("/{dept_id}", response_model=schemas.DepartmentOut)
def update_department(
    dept_id: int,
    data: schemas.DepartmentUpdate,
    db: Session = Depends(get_db),
):
    return crud.update_department(db, dept_id, data)


@router.delete("/{dept_id}", status_code=204)
def delete_department(
    dept_id: int,
    mode: Annotated[str, Query(pattern="^(cascade|reassign)$")],
    reassign_to_department_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    crud.delete_department(db, dept_id, mode, reassign_to_department_id)


@router.post("/{dept_id}/employees/", response_model=schemas.EmployeeOut, status_code=201)
def create_employee(
    dept_id: int,
    data: schemas.EmployeeCreate,
    db: Session = Depends(get_db),
):
    return crud.create_employee(db, dept_id, data)
