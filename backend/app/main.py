from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import router
from .config import get_settings
from .db import connect, init_db
from .seed import seed_sample


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    db = connect(settings.db_url)
    init_db(db)
    if settings.seed_sample:
        seed_sample(db)
    db.close()
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Marketplace analytics", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(get_settings().cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


app = create_app()
