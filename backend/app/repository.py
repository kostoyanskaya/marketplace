from __future__ import annotations

from typing import Any

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from .models import (
    Expense, Product, ProductMapping, Receipt, Sale, SaleReturn, SyncRun,
)


def _row(obj: Any) -> dict[str, Any]:
    columns = inspect(obj).mapper.column_attrs
    return {c.key: getattr(obj, c.key) for c in columns}


def _all(db: Session, query) -> list[dict[str, Any]]:
    return [_row(obj) for obj in db.scalars(query)]


def _upsert(db: Session, model, key: dict, values: dict):
    obj = None
    if all(v is not None for v in key.values()):
        obj = db.scalar(select(model).filter_by(**key))
    if obj is None:
        obj = model(**key, **values)
        db.add(obj)
    else:
        for name, value in values.items():
            setattr(obj, name, value)
    db.flush()
    return obj


def list_products(db: Session) -> list[dict]:
    return _all(db, select(Product).order_by(Product.name))


def create_product(db: Session, sku: str, name: str) -> int:
    product = Product(sku=sku, name=name)
    db.add(product)
    db.flush()
    return product.id


def product_exists(db: Session, product_id: int) -> bool:
    return db.get(Product, product_id) is not None


def find_product_by_sku(db: Session, sku: str) -> int | None:
    return db.scalar(select(Product.id).where(Product.sku == sku))


def add_mapping(db: Session, product_id: int, mp: str, ref: str) -> None:
    _find = select(ProductMapping.id).filter_by(
        marketplace=mp, external_id=ref
    )
    if db.scalar(_find) is None:
        db.add(ProductMapping(
            product_id=product_id, marketplace=mp, external_id=ref
        ))
        db.flush()


def resolve_product(
    db: Session, mp: str, ref: str, name: str | None = None
) -> int:
    found = db.scalar(
        select(ProductMapping.product_id).filter_by(
            marketplace=mp, external_id=ref
        )
    )
    if found is not None:
        return found
    sku = f"{mp}-{ref}"
    pid = find_product_by_sku(db, sku) or create_product(
        db, sku, name or sku
    )
    add_mapping(db, pid, mp, ref)
    return pid


def save_receipt(
    db: Session,
    date: str,
    product_id: int,
    qty: int,
    unit_cost: float,
    supplier: str | None = None,
    external_id: str | None = None,
) -> None:
    _upsert(
        db, Receipt, {"external_id": external_id},
        {"date": date, "product_id": product_id, "qty": qty,
         "unit_cost": unit_cost, "supplier": supplier},
    )


def list_receipts(db: Session) -> list[dict]:
    query = (
        select(Receipt, Product.name)
        .join(Product, Product.id == Receipt.product_id)
        .order_by(Receipt.date.desc(), Receipt.id.desc())
    )
    return [{**_row(r), "product": name} for r, name in db.execute(query)]


# ---- sales ------------------------------------------------------------
def save_sale(
    db: Session,
    mp: str,
    date: str,
    product_id: int,
    qty: int,
    price: float,
    external_id: str | None = None,
) -> int:
    sale = _upsert(
        db, Sale, {"marketplace": mp, "external_id": external_id},
        {"date": date, "product_id": product_id, "qty": qty,
         "price": price},
    )
    return sale.id


def find_sale_id(db: Session, mp: str, external_id: str) -> int | None:
    return db.scalar(
        select(Sale.id).filter_by(marketplace=mp, external_id=external_id)
    )


def save_return(
    db: Session, date: str, sale_id: int, qty: int, external_id: str
) -> None:
    _upsert(
        db, SaleReturn, {"external_id": external_id},
        {"date": date, "sale_id": sale_id, "qty": qty},
    )


def save_expense(
    db: Session,
    mp: str,
    date: str,
    kind: str,
    amount: float,
    product_id: int | None = None,
    sale_id: int | None = None,
    external_id: str | None = None,
) -> None:
    _upsert(
        db, Expense, {"marketplace": mp, "external_id": external_id},
        {"date": date, "kind": kind, "amount": amount,
         "product_id": product_id, "sale_id": sale_id},
    )


def raw_receipts(db: Session) -> list[dict]:
    return _all(db, select(Receipt))


def raw_sales(db: Session) -> list[dict]:
    return _all(db, select(Sale).order_by(Sale.date, Sale.id))


def raw_returns(db: Session) -> list[dict]:
    return _all(db, select(SaleReturn))


def raw_expenses(db: Session) -> list[dict]:
    return _all(db, select(Expense))


# ---- sync log ---------------------------------------------------------
def log_sync(db: Session, **fields: Any) -> None:
    db.add(SyncRun(**fields))
    db.flush()


def list_sync_runs(db: Session, limit: int = 20) -> list[dict]:
    query = select(SyncRun).order_by(SyncRun.id.desc()).limit(limit)
    return _all(db, query)
