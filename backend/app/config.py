from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent.parent


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


@dataclass(frozen=True)
class Settings:
    db_path: str
    database_url: str
    cors_origins: tuple[str, ...]
    ozon_client_id: str
    ozon_api_key: str
    wb_token: str
    seed_sample: bool
    sync_days: int

    @property
    def db_url(self) -> str:
        """DATABASE_URL wins; otherwise a SQLite file at DB_PATH."""
        return self.database_url or self.db_path

    @property
    def ozon_live(self) -> bool:
        return bool(self.ozon_client_id and self.ozon_api_key)

    @property
    def wb_live(self) -> bool:
        return bool(self.wb_token)

    def mode(self, marketplace: str) -> str:
        live = self.ozon_live if marketplace == "ozon" else self.wb_live
        return "live" if live else "demo"


def get_settings() -> Settings:
    default_db = str(BASE_DIR / "data" / "app.db")
    return Settings(
        db_path=_env("DB_PATH", default_db),
        database_url=_env("DATABASE_URL"),
        cors_origins=tuple(
            o.strip() for o in _env(
                "CORS_ORIGINS", "http://localhost:5173"
            ).split(",") if o.strip()
        ),
        ozon_client_id=_env("OZON_CLIENT_ID"),
        ozon_api_key=_env("OZON_API_KEY"),
        wb_token=_env("WB_TOKEN"),
        seed_sample=_env("SEED_SAMPLE", "1") != "0",
        sync_days=int(_env("SYNC_DAYS", "30")),
    )
