import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.catalog import CATALOG
from app.config import settings
from app.db import SessionLocal
from app.migrations import run_migrations
from app.models import Coin, Role, User
from app.rbac import seed_roles
from app.routers import admin, alerts, analytics, auth, coins, news, users
from app.scheduler import run_forever
from app.security import hash_password
from app.services.news import seed_sources

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def init_data(db) -> None:
    """Role, konto superadministratora, kryptowaluty i kanały RSS."""
    seed_roles(db)
    if not db.scalar(select(User).join(Role).where(Role.name == "superadmin")):
        role = db.scalar(select(Role).where(Role.name == "superadmin"))
        db.add(User(email=settings.superadmin_email, password_hash=hash_password(settings.superadmin_password), role=role))
    known = set(db.scalars(select(Coin.symbol)))
    db.add_all(Coin(symbol=c.symbol, name=c.name) for c in CATALOG if c.symbol not in known)
    db.commit()
    seed_sources(db)


@asynccontextmanager
async def lifespan(app: FastAPI):
    run_migrations()
    with SessionLocal() as db:
        init_data(db)
    task = None
    if os.getenv("ENABLE_SCHEDULER", "1") == "1":
        task = asyncio.create_task(run_forever())
    yield
    if task:
        task.cancel()


app = FastAPI(title="Ducky API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
for r in (auth, users, coins, news, analytics, alerts, admin):
    app.include_router(r.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
