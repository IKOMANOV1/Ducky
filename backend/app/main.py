import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.config import settings
from app.db import Base, SessionLocal, engine
from app.models import Coin, Role, User
from app.rbac import seed_roles
from app.catalog import CATALOG
from app.routers import auth, coins, news, users
from app.scheduler import run_forever
from app.security import hash_password

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def init_data(db) -> None:
    """Role, konto superadministratora i lista domyślnych kryptowalut."""
    seed_roles(db)
    if not db.scalar(select(User).join(Role).where(Role.name == "superadmin")):
        role = db.scalar(select(Role).where(Role.name == "superadmin"))
        db.add(User(email=settings.superadmin_email, password_hash=hash_password(settings.superadmin_password), role=role))
    known = set(db.scalars(select(Coin.symbol)))
    db.add_all(Coin(symbol=c.symbol, name=c.name) for c in CATALOG if c.symbol not in known)
    db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Na etapie 1 tabele tworzone są automatycznie; w etapie 2 przejdziemy na migracje Alembic.
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        init_data(db)
    task = None
    if os.getenv("ENABLE_SCHEDULER", "1") == "1":
        task = asyncio.create_task(run_forever())
    yield
    if task:
        task.cancel()


app = FastAPI(title="Ducky API", version="0.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(coins.router)
app.include_router(news.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
