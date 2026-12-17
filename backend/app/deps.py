from __future__ import annotations

from typing import Iterator

from .config import Settings, get_settings
from .db import connect


def get_db() -> Iterator:
    db = connect(get_settings().db_url)
    try:
        yield db
    finally:
        db.close()


def settings_dep() -> Settings:
    return get_settings()
