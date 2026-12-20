from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.config import settings
from app.db import Base, SessionLocal, engine
from app.models import Coin, Role, User
from app.rbac import seed_roles
from app.routers import auth, coins, users
from app.security import hash_password

DEFAULT_COINS = [("BTC", "Bitcoin"), ("ETH", "Ethereum"), ("SOL", "Solana"), ("BNB", "BNB"), ("XRP", "XRP")]


def init_data(db) -> None:
    """Role, konto superadministratora i lista domyślnych kryptowalut."""
    seed_roles(db)
    if not db.scalar(select(User).join(Role).where(Role.name == "superadmin")):
        role = db.scalar(select(Role).where(Role.name == "superadmin"))
        db.add(User(email=settings.superadmin_email, password_hash=hash_password(settings.superadmin_password), role=role))
    known = set(db.scalars(select(Coin.symbol)))
    db.add_all(Coin(symbol=s, name=n) for s, n in DEFAULT_COINS if s not in known)
    db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Na etapie 1 tabele tworzone są automatycznie; w etapie 2 przejdziemy na migracje Alembic.
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        init_data(db)
    yield


app = FastAPI(title="Ducky API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(coins.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
