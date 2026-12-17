from __future__ import annotations

import datetime as dt
from typing import Any

from sqlalchemy.orm import Session

from . import repository as repo
from .config import Settings
from .integrations import build_clients
from .integrations.base import MarketplaceClient
from .integrations.demo import CATALOG


def ensure_demo_catalog(db: Session) -> None:
    for item in CATALOG:
        pid = repo.find_product_by_sku(db, item["sku"])
        if pid is None:
            pid = repo.create_product(db, item["sku"], item["name"])
        repo.add_mapping(db, pid, "ozon", item["ozon"])
        repo.add_mapping(db, pid, "wb", item["wb"])


def sync_client(
    db: Session,
    client: MarketplaceClient,
    start: dt.date,
    end: dt.date,
) -> int:
    mp = client.code
    if not client.live:
        ensure_demo_catalog(db)
    count = 0

    for rec in client.fetch_receipts(start, end):
        pid = repo.resolve_product(db, mp, rec.product_ref)
        repo.save_receipt(
            db, rec.date, pid, rec.qty, rec.unit_cost,
            "demo" if not client.live else None, rec.external_id,
        )
        count += 1

    for sale in client.fetch_sales(start, end):
        pid = repo.resolve_product(
            db, mp, sale.product_ref, sale.product_name
        )
        repo.save_sale(
            db, mp, sale.date, pid, sale.qty, sale.price,
            sale.external_id,
        )
        count += 1

    for ret in client.fetch_returns(start, end):
        sale_id = repo.find_sale_id(db, mp, ret.sale_external_id)
        if sale_id is not None:
            repo.save_return(db, ret.date, sale_id, ret.qty,
                             ret.external_id)
            count += 1

    for exp in client.fetch_expenses(start, end):
        sale_id = None
        if exp.sale_external_id:
            sale_id = repo.find_sale_id(db, mp, exp.sale_external_id)
        pid = None
        if exp.product_ref:
            pid = repo.resolve_product(db, mp, exp.product_ref)
        repo.save_expense(
            db, mp, exp.date, exp.kind, exp.amount, pid, sale_id,
            exp.external_id,
        )
        count += 1
    return count


def run_sync(
    db: Session, settings: Settings, days: int | None = None
) -> list[dict[str, Any]]:
    end = dt.date.today()
    start = end - dt.timedelta(days=(days or settings.sync_days) - 1)
    report = []
    for mp, client in build_clients(settings).items():
        info: dict[str, Any] = {
            "marketplace": mp,
            "mode": "live" if client.live else "demo",
            "date_from": start.isoformat(),
            "date_to": end.isoformat(),
            "fetched": 0,
            "status": "ok",
            "message": None,
        }
        try:
            info["fetched"] = sync_client(db, client, start, end)
            db.commit()
        except Exception as exc:  # one marketplace must not stop another
            db.rollback()
            info["status"] = "error"
            info["message"] = f"{type(exc).__name__}: {exc}"[:300]
        repo.log_sync(db, **info)
        db.commit()
        report.append(info)
    return report
