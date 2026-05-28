import logging
from typing import Optional, Set

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Department, Employee
from app.schemas import DepartmentCreate, DepartmentUpdate, EmployeeCreate

logger = logging.getLogger(__name__)


# ── Helpers ───────────────────────────────────────────────────────────────────

def get_department_or_404(db: Session, dept_id: int) -> Department:
    dept = db.get(Department, dept_id)
    if not dept:
        raise HTTPException(status_code=404, detail=f"Department {dept_id} not found")
    return dept


def _check_name_unique(
    db: Session,
    name: str,
    parent_id: Optional[int],
    exclude_id: Optional[int] = None,
) -> None:
    """Имя подразделения должно быть уникально в пределах одного parent."""
    q = db.query(Department).filter(
        Department.name == name,
        Department.parent_id == parent_id,
    )
    if exclude_id is not None:
        q = q.filter(Department.id != exclude_id)
    if q.first():
        raise HTTPException(
            status_code=409,
            detail=f"Department '{name}' already exists under the same parent",
        )


def _get_descendant_ids(db: Session, dept_id: int) -> Set[int]:
    """Все ID дочерних подразделений (рекурсивно)."""
    result: Set[int] = set()
    queue = [dept_id]
    while queue:
        current = queue.pop()
        rows = db.query(Department.id).filter(Department.parent_id == current).all()
        for (child_id,) in rows:
            if child_id not in result:
                result.add(child_id)
                queue.append(child_id)
    return result


# ── Department CRUD ───────────────────────────────────────────────────────────

def create_department(db: Session, data: DepartmentCreate) -> Department:
    if data.parent_id is not None:
        get_department_or_404(db, data.parent_id)

    _check_name_unique(db, data.name, data.parent_id)

    dept = Department(name=data.name, parent_id=data.parent_id)
    db.add(dept)
    db.commit()
    db.refresh(dept)
    logger.info("Created department id=%d name=%r", dept.id, dept.name)
    return dept


def update_department(
    db: Session, dept_id: int, data: DepartmentUpdate
) -> Department:
    dept = get_department_or_404(db, dept_id)
    updated_fields = data.model_fields_set  # только явно переданные поля

    new_name = data.name if "name" in updated_fields else dept.name
    # Если parent_id явно передан (даже null) — меняем; иначе оставляем
    new_parent_id = data.parent_id if "parent_id" in updated_fields else dept.parent_id

    if "parent_id" in updated_fields and data.parent_id is not None:
        if data.parent_id == dept_id:
            raise HTTPException(
                status_code=409, detail="Department cannot be its own parent"
            )
        descendants = _get_descendant_ids(db, dept_id)
        if data.parent_id in descendants:
            raise HTTPException(
                status_code=409,
                detail="Cannot move department into its own subtree (cycle detected)",
            )
        get_department_or_404(db, data.parent_id)  # новый parent должен существовать

    if updated_fields:
        _check_name_unique(db, new_name, new_parent_id, exclude_id=dept_id)

    dept.name = new_name
    dept.parent_id = new_parent_id
    db.commit()
    db.refresh(dept)
    logger.info("Updated department id=%d", dept_id)
    return dept


def get_department_detail(
    db: Session,
    dept_id: int,
    depth: int,
    include_employees: bool,
    sort_by: str = "created_at",
) -> dict:
    dept = get_department_or_404(db, dept_id)
    return _build_tree(db, dept, depth, include_employees, sort_by)


def _build_tree(
    db: Session,
    dept: Department,
    depth: int,
    include_employees: bool,
    sort_by: str,
) -> dict:
    node: dict = {
        "id": dept.id,
        "name": dept.name,
        "parent_id": dept.parent_id,
        "created_at": dept.created_at,
        "employees": [],
        "children": [],
    }

    if include_employees:
        q = db.query(Employee).filter(Employee.department_id == dept.id)
        if sort_by == "full_name":
            q = q.order_by(Employee.full_name)
        else:
            q = q.order_by(Employee.created_at)
        node["employees"] = q.all()

    if depth > 0:
        kids = db.query(Department).filter(Department.parent_id == dept.id).all()
        node["children"] = [
            _build_tree(db, kid, depth - 1, include_employees, sort_by)
            for kid in kids
        ]

    return node


def delete_department(
    db: Session,
    dept_id: int,
    mode: str,
    reassign_to_department_id: Optional[int] = None,
) -> None:
    dept = get_department_or_404(db, dept_id)

    if mode == "reassign":
        if reassign_to_department_id is None:
            raise HTTPException(
                status_code=400,
                detail="reassign_to_department_id is required when mode=reassign",
            )
        get_department_or_404(db, reassign_to_department_id)

        # Переводим сотрудников из всего поддерева в целевой отдел
        all_ids = {dept_id} | _get_descendant_ids(db, dept_id)
        db.query(Employee).filter(Employee.department_id.in_(all_ids)).update(
            {"department_id": reassign_to_department_id},
            synchronize_session=False,
        )

    db.delete(dept)
    db.commit()
    logger.info("Deleted department id=%d mode=%s", dept_id, mode)


# ── Employee CRUD ─────────────────────────────────────────────────────────────

def create_employee(db: Session, dept_id: int, data: EmployeeCreate) -> Employee:
    get_department_or_404(db, dept_id)

    emp = Employee(
        department_id=dept_id,
        full_name=data.full_name,
        position=data.position,
        hired_at=data.hired_at,
    )
    db.add(emp)
    db.commit()
    db.refresh(emp)
    logger.info("Created employee id=%d in dept=%d", emp.id, dept_id)
    return emp
