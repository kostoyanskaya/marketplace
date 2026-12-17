from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from . import repository as repo

YEAR = dt.date.today().year

PRODUCTS = [
    ("A", "Товар А", "1001", "2001"),
    ("B", "Товар Б", "1002", "2002"),
]
RECEIPTS = [
    (1, "A", 1, 800),
    (3, "A", 3, 1000),
    (4, "B", 5, 600),
]
SALES = [
    (5, "ozon", "A", 2, 1500, 300, 100, 150),
    (6, "wb", "A", 1, 1500, 150, 50, 100),
    (7, "ozon", "B", 2, 1200, 240, 120, 80),
]


def _day(day: int) -> str:
    return dt.date(YEAR, 12, day).isoformat()


def seed_sample(db: Session) -> bool:
    """Insert the assignment data once; return True if it was added."""
    if repo.list_products(db):
        return False
    ids = {}
    for sku, name, ozon_ref, wb_ref in PRODUCTS:
        ids[sku] = repo.create_product(db, sku, name)
        repo.add_mapping(db, ids[sku], "ozon", ozon_ref)
        repo.add_mapping(db, ids[sku], "wb", wb_ref)
    for day, sku, qty, cost in RECEIPTS:
        repo.save_receipt(db, _day(day), ids[sku], qty, cost, "Закупка")
    for day, mp, sku, qty, price, comm, logi, ads in SALES:
        sale_id = repo.save_sale(db, mp, _day(day), ids[sku], qty, price)
        for kind, amount in (
            ("commission", comm), ("logistics", logi), ("advertising", ads)
        ):
            repo.save_expense(
                db, mp, _day(day), kind, amount, ids[sku], sale_id
            )
    db.commit()
    return True
