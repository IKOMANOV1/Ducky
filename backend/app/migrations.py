"""Uruchamianie migracji Alembic przy starcie aplikacji."""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.config import settings
from app.db import engine

log = logging.getLogger(__name__)
BASE = Path(__file__).resolve().parent.parent
BASELINE = "0001"  # schemat z etapu 2, tworzony wcześniej przez create_all()


def alembic_config() -> Config:
    cfg = Config(str(BASE / "alembic.ini"))
    cfg.set_main_option("script_location", str(BASE / "migrations"))
    cfg.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))
    return cfg


def run_migrations() -> None:
    cfg = alembic_config()
    tables = set(inspect(engine).get_table_names())
    if "users" in tables and "alembic_version" not in tables:
        # Baza utworzona przed wprowadzeniem migracji: oznaczamy ją jako schemat bazowy,
        # a brakujące zmiany doda kolejna migracja — dane zostają zachowane.
        log.info("Istniejąca baza bez historii migracji — oznaczam jako %s", BASELINE)
        command.stamp(cfg, BASELINE)
    command.upgrade(cfg, "head")
