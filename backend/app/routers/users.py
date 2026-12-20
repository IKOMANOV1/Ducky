"""Zarządzanie użytkownikami zgodnie z hierarchią ról."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import AuditLog, Role, User
from app.rbac import can_assign, can_manage
from app.schemas import BlockIn, RoleChangeIn, UserOut
from app.security import require

router = APIRouter(prefix="/api/users", tags=["users"])


def _log(db: Session, actor: User, action: str, target: User, details: str = "") -> None:
    db.add(AuditLog(actor_id=actor.id, action=action, target=f"user:{target.id}", details=details))


def _get_target(db: Session, actor: User, user_id: int) -> User:
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono użytkownika")
    if not can_manage(actor, target):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Nie można zarządzać kontem o równej lub wyższej roli")
    return target


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(require("users.manage"))):
    return [UserOut.from_model(u) for u in db.scalars(select(User).order_by(User.id))]


@router.patch("/{user_id}/role", response_model=UserOut)
def change_role(
    user_id: int,
    data: RoleChangeIn,
    db: Session = Depends(get_db),
    actor: User = Depends(require("users.manage")),
):
    target = _get_target(db, actor, user_id)
    role = db.scalar(select(Role).where(Role.name == data.role))
    if not role:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Nieznana rola")
    if not can_assign(actor, role):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Można nadać tylko rolę niższą od własnej")
    old = target.role.name
    target.role = role
    _log(db, actor, "role.change", target, f"{old} -> {role.name}")
    db.commit()
    return UserOut.from_model(target)


@router.post("/{user_id}/block", response_model=UserOut)
def block_user(
    user_id: int,
    data: BlockIn,
    db: Session = Depends(get_db),
    actor: User = Depends(require("users.block")),
):
    target = _get_target(db, actor, user_id)
    target.blocked_until = datetime.now(timezone.utc) + timedelta(hours=data.hours)
    _log(db, actor, "user.block", target, f"{data.hours} h")
    db.commit()
    return UserOut.from_model(target)


@router.get("/audit")
def audit_log(db: Session = Depends(get_db), _: User = Depends(require("audit.read"))):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(200))
    return [
        {"id": r.id, "actor_id": r.actor_id, "action": r.action, "target": r.target,
         "details": r.details, "created_at": r.created_at}
        for r in rows
    ]
