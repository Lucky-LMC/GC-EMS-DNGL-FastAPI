from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.responses import success
from app.core.security import get_current_user, hash_password
from app.db.session import get_db
from app.models.entities import Role, User, UserRole
from app.schemas.system_admin import (
    AdminUserCreate,
    AdminUserOut,
    AdminUserUpdate,
    RoleCreate,
    RoleOut,
    RoleUpdate,
    UserRoleBindingUpdate,
)

router = APIRouter(prefix="/api/system", tags=["system-admin"])


@router.get("/users")
def list_users(
    keyword: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(User).options(selectinload(User.user_roles).selectinload(UserRole.role)).where(User.is_deleted.is_(False))
    if keyword:
        stmt = stmt.where((User.username.like(f"%{keyword}%")) | (User.real_name.like(f"%{keyword}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(User.id).offset((page - 1) * page_size).limit(page_size)).all()
    return success(
        {
            "items": [_user_out(row) for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("/users")
def create_user(payload: AdminUserCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    existing = db.scalar(select(User).where(User.username == payload.username, User.is_deleted.is_(False)))
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    data = payload.model_dump()
    password = data.pop("password")
    user = User(**data, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return success(_user_out(user))


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    payload: AdminUserUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    user = _get_user_or_404(db, user_id)
    data = payload.model_dump(exclude_unset=True)
    if "password" in data:
        user.password_hash = hash_password(data.pop("password"))
    for key, value in data.items():
        setattr(user, key, value)
    db.commit()
    return success(_user_out(user))


@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    user = _get_user_or_404(db, user_id)
    user.is_deleted = True
    db.commit()
    return success({"id": user_id})


@router.get("/users/{user_id}/roles")
def get_user_roles(user_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    user = _get_user_or_404(db, user_id)
    roles = [ur.role for ur in user.user_roles]
    return success(
        {
            "user_id": user_id,
            "roles": [RoleOut.model_validate(r).model_dump() for r in roles],
        }
    )


@router.put("/users/{user_id}/roles")
def update_user_roles(
    user_id: int,
    payload: UserRoleBindingUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    user = _get_user_or_404(db, user_id)
    # Clear old roles
    db.execute(UserRole.__table__.delete().where(UserRole.user_id == user_id))
    # Add new roles
    for role_id in payload.role_ids:
        db.add(UserRole(user_id=user_id, role_id=role_id))
    db.commit()
    db.refresh(user)
    return success(_user_out(user))


@router.get("/roles")
def list_roles(
    keyword: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Role).where(Role.is_deleted.is_(False))
    if keyword:
        stmt = stmt.where((Role.name.like(f"%{keyword}%")) | (Role.code.like(f"%{keyword}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(Role.id).offset((page - 1) * page_size).limit(page_size)).all()
    return success(
        {
            "items": [_role_out(db, row) for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("/roles")
def create_role(payload: RoleCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    existing = db.scalar(select(Role).where(Role.code == payload.code, Role.is_deleted.is_(False)))
    if existing:
        raise HTTPException(status_code=400, detail="Role code already exists")
    role = Role(**payload.model_dump())
    db.add(role)
    db.commit()
    db.refresh(role)
    return success(_role_out(db, role))


@router.put("/roles/{role_id}")
def update_role(role_id: int, payload: RoleUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    role = _get_role_or_404(db, role_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(role, key, value)
    db.commit()
    return success(_role_out(db, role))


@router.delete("/roles/{role_id}")
def delete_role(role_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    role = _get_role_or_404(db, role_id)
    # Check if any user is bound to this role
    bound_count = db.scalar(select(func.count()).where(UserRole.role_id == role_id)) or 0
    if bound_count > 0:
        raise HTTPException(status_code=400, detail="Cannot delete role with bound users")
    role.is_deleted = True
    db.commit()
    return success({"id": role_id})


def _get_user_or_404(db: Session, user_id: int) -> User:
    user = db.scalar(
        select(User).options(selectinload(User.user_roles).selectinload(UserRole.role)).where(User.id == user_id, User.is_deleted.is_(False))
    )
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def _get_role_or_404(db: Session, role_id: int) -> Role:
    role = db.get(Role, role_id)
    if role is None or role.is_deleted:
        raise HTTPException(status_code=404, detail="Role not found")
    return role


def _user_out(user: User) -> dict:
    data = AdminUserOut.model_validate(user).model_dump()
    data["role_ids"] = [ur.role_id for ur in user.user_roles]
    data["role_names"] = [ur.role.name for ur in user.user_roles if ur.role]
    return data


def _role_out(db: Session, role: Role) -> dict:
    data = RoleOut.model_validate(role).model_dump()
    data["user_count"] = db.scalar(select(func.count()).where(UserRole.role_id == role.id)) or 0
    return data
