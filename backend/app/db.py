from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from .models import Base

MEMORY = "sqlite://"


def to_url(target: str) -> str:
    """Accept a full SQLAlchemy URL, ':memory:' or a file path."""
    if target == ":memory:":
        return MEMORY
    if "://" in target:
        return target
    path = Path(target).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{path}"


def _build_engine(url: str) -> Engine:
    options: dict = {}
    if url.startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False}
        if url == MEMORY:
            options["poolclass"] = StaticPool
    engine = create_engine(url, **options)
    if url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(dbapi_conn, _record):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys = ON")
            cursor.close()

    return engine


@lru_cache(maxsize=None)
def _shared_engine(url: str) -> Engine:
    return _build_engine(url)


def connect(target: str) -> Session:
    url = to_url(target)
    engine = _build_engine(url) if url == MEMORY else _shared_engine(url)
    return Session(engine, expire_on_commit=False)


def init_db(db: Session) -> None:
    Base.metadata.create_all(db.get_bind())
    db.commit()
