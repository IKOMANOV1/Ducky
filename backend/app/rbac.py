"""Definicja ról, uprawnień i reguł hierarchii (RBAC)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Permission, Role, User

# Uprawnienia systemu: kod -> opis.
PERMISSIONS: dict[str, str] = {
    "watchlist.manage": "Zarządzanie własną listą obserwowanych kryptowalut",
    "alerts.manage": "Tworzenie własnych alertów",
    "news.report": "Zgłaszanie błędnych lub fałszywych wiadomości",
    "news.moderate": "Moderowanie wiadomości (oznaczanie, łączenie, poprawa powiązań)",
    "users.block": "Czasowe blokowanie użytkowników",
    "users.manage": "Zarządzanie kontami i rolami użytkowników",
    "sources.manage": "Zarządzanie źródłami danych i progami detektorów",
    "audit.read": "Przeglądanie dziennika działań",
}

# Role w kolejności hierarchii: nazwa -> (poziom, uprawnienia).
_USER = ["watchlist.manage", "alerts.manage", "news.report"]
_MODERATOR = _USER + ["news.moderate", "users.block"]
_ADMIN = _MODERATOR + ["users.manage", "sources.manage", "audit.read"]

ROLES: dict[str, tuple[int, list[str]]] = {
    "user": (10, _USER),
    "moderator": (20, _MODERATOR),
    "admin": (30, _ADMIN),
    "superadmin": (40, _ADMIN),
}


def seed_roles(db: Session) -> None:
    """Tworzy brakujące role i uprawnienia (idempotentnie)."""
    perms = {p.code: p for p in db.scalars(select(Permission))}
    for code, desc in PERMISSIONS.items():
        if code not in perms:
            perms[code] = Permission(code=code, description=desc)
            db.add(perms[code])

    existing = {r.name: r for r in db.scalars(select(Role))}
    for name, (level, codes) in ROLES.items():
        role = existing.get(name) or Role(name=name, level=level)
        role.level = level
        role.permissions = [perms[c] for c in codes]
        db.add(role)
    db.commit()


def can_manage(actor: User, target: User) -> bool:
    """Użytkownik może zarządzać tylko kontami o niższym poziomie niż własny."""
    return actor.role.level > target.role.level


def can_assign(actor: User, role: Role) -> bool:
    """Można nadać wyłącznie rolę o poziomie niższym niż własny."""
    return actor.role.level > role.level
