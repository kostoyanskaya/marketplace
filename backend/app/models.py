from __future__ import annotations

import datetime as dt

from sqlalchemy import (
    CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String,
    UniqueConstraint, func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

MARKETPLACE_CHECK = "marketplace IN ('ozon', 'wb')"


class Base(DeclarativeBase):
    pass


class Product(Base):
    """One product of the company (internal article)."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )


class ProductMapping(Base):

    __tablename__ = "product_mappings"
    __table_args__ = (
        UniqueConstraint("marketplace", "external_id"),
        CheckConstraint(MARKETPLACE_CHECK),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    marketplace: Mapped[str] = mapped_column(String(10))
    external_id: Mapped[str] = mapped_column(String(64))


class Receipt(Base):
    """A purchase. Every row is one FIFO lot."""

    __tablename__ = "receipts"
    __table_args__ = (
        CheckConstraint("qty > 0"),
        CheckConstraint("unit_cost >= 0"),
        Index("ix_receipts_product", "product_id", "date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[str] = mapped_column(String(10))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    qty: Mapped[int] = mapped_column(Integer)
    unit_cost: Mapped[float] = mapped_column(Float)
    supplier: Mapped[str | None] = mapped_column(String(200))
    external_id: Mapped[str | None] = mapped_column(
        String(128), unique=True
    )


class Sale(Base):
    __tablename__ = "sales"
    __table_args__ = (
        UniqueConstraint("marketplace", "external_id"),
        CheckConstraint(MARKETPLACE_CHECK),
        CheckConstraint("qty > 0"),
        CheckConstraint("price >= 0"),
        Index("ix_sales_product", "product_id", "date"),
        Index("ix_sales_date", "date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[str] = mapped_column(String(10))
    marketplace: Mapped[str] = mapped_column(String(10))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    qty: Mapped[int] = mapped_column(Integer)
    price: Mapped[float] = mapped_column(Float)  # per unit
    external_id: Mapped[str | None] = mapped_column(String(128))


class SaleReturn(Base):
    __tablename__ = "sale_returns"
    __table_args__ = (CheckConstraint("qty > 0"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[str] = mapped_column(String(10))
    sale_id: Mapped[int] = mapped_column(ForeignKey("sales.id"))
    qty: Mapped[int] = mapped_column(Integer)
    external_id: Mapped[str | None] = mapped_column(
        String(128), unique=True
    )


class Expense(Base):

    __tablename__ = "expenses"
    __table_args__ = (
        UniqueConstraint("marketplace", "external_id"),
        CheckConstraint(MARKETPLACE_CHECK),
        CheckConstraint(
            "kind IN ('commission', 'logistics', 'advertising', 'other')"
        ),
        Index("ix_expenses_sale", "sale_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[str] = mapped_column(String(10))
    marketplace: Mapped[str] = mapped_column(String(10))
    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id")
    )
    sale_id: Mapped[int | None] = mapped_column(ForeignKey("sales.id"))
    kind: Mapped[str] = mapped_column(String(20))
    amount: Mapped[float] = mapped_column(Float)
    external_id: Mapped[str | None] = mapped_column(String(128))


class SyncRun(Base):
    __tablename__ = "sync_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    marketplace: Mapped[str] = mapped_column(String(10))
    mode: Mapped[str] = mapped_column(String(10))  # live | demo
    status: Mapped[str] = mapped_column(String(10))  # ok | error
    date_from: Mapped[str] = mapped_column(String(10))
    date_to: Mapped[str] = mapped_column(String(10))
    fetched: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[str | None] = mapped_column(String(300))
    finished_at: Mapped[dt.datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
