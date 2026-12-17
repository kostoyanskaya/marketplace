from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import analytics
from . import repository as repo
from .config import Settings
from .deps import get_db, settings_dep
from .domain import EXPENSE_LABELS, MARKETPLACE_LABELS
from .schemas import ProductIn, ReceiptIn, SaleIn, SyncIn
from .sync import run_sync

router = APIRouter(prefix="/api")

Db = Depends(get_db)


def _period(
    date_from: dt.date | None = Query(None),
    date_to: dt.date | None = Query(None),
) -> tuple[str | None, str | None]:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(422, "date_from must not exceed date_to")
    return (
        date_from.isoformat() if date_from else None,
        date_to.isoformat() if date_to else None,
    )


def _require_product(db: Session, product_id: int) -> None:
    if not repo.product_exists(db, product_id):
        raise HTTPException(404, f"Product {product_id} not found")


@router.get("/meta")
def meta(settings: Settings = Depends(settings_dep)):
    return {
        "modes": {m: settings.mode(m) for m in MARKETPLACE_LABELS},
        "marketplaces": MARKETPLACE_LABELS,
        "expense_kinds": EXPENSE_LABELS,
    }


@router.get("/products")
def products(db=Db):
    return repo.list_products(db)


@router.post("/products", status_code=201)
def create_product(body: ProductIn, db=Db):
    try:
        pid = repo.create_product(db, body.sku, body.name)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "SKU already exists") from None
    db.commit()
    return {"id": pid}


@router.get("/receipts")
def receipts(db=Db):
    return repo.list_receipts(db)


@router.post("/receipts", status_code=201)
def add_receipt(body: ReceiptIn, db=Db):
    _require_product(db, body.product_id)
    repo.save_receipt(
        db, body.date.isoformat(), body.product_id, body.qty,
        body.unit_cost, body.supplier,
    )
    db.commit()
    return analytics.summary(db)["kpi"]


@router.get("/sales")
def sales(period=Depends(_period), db=Db):
    return analytics.sale_lines(db, *period)


@router.post("/sales", status_code=201)
def add_sale(body: SaleIn, db=Db):
    _require_product(db, body.product_id)
    day = body.date.isoformat()
    sale_id = repo.save_sale(
        db, body.marketplace, day, body.product_id, body.qty, body.price
    )
    for kind in ("commission", "logistics", "advertising"):
        amount = getattr(body, kind)
        if amount:
            repo.save_expense(
                db, body.marketplace, day, kind, amount,
                body.product_id, sale_id,
            )
    db.commit()
    return {"id": sale_id}


@router.get("/summary")
def summary(period=Depends(_period), db=Db):
    return analytics.summary(db, *period)


@router.get("/stock")
def stock(date_to: dt.date | None = Query(None), db=Db):
    as_of = date_to.isoformat() if date_to else None
    return analytics.stock_snapshot(db, as_of)


@router.get("/report/sql")
def sql_report(period=Depends(_period), db=Db):
    return analytics.sql_report(db, *period)


@router.post("/sync")
def sync(
    body: SyncIn | None = None,
    db=Db,
    settings: Settings = Depends(settings_dep),
):
    days = body.days if body else None
    return run_sync(db, settings, days)


@router.get("/sync/runs")
def sync_runs(db=Db):
    return repo.list_sync_runs(db)
