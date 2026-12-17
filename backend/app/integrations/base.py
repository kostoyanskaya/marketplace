"""Marketplace-neutral records and the client interface.

Every marketplace adapter converts its own API format into these
records. The rest of the system never sees raw Ozon / WB payloads.
"""
from __future__ import annotations

import datetime as dt
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class SaleRecord:
    external_id: str
    date: str
    product_ref: str  # marketplace identifier (Ozon sku / WB nm_id)
    product_name: str
    qty: int
    price: float  # per unit


@dataclass(frozen=True)
class ReturnRecord:
    external_id: str
    date: str
    sale_external_id: str
    qty: int


@dataclass(frozen=True)
class ExpenseRecord:
    external_id: str
    date: str
    kind: str
    amount: float
    sale_external_id: str | None = None
    product_ref: str | None = None


@dataclass(frozen=True)
class ReceiptRecord:
    external_id: str
    date: str
    product_ref: str
    qty: int
    unit_cost: float


class MarketplaceClient(ABC):
    code: str
    live: bool

    @abstractmethod
    def fetch_sales(
        self, start: dt.date, end: dt.date
    ) -> list[SaleRecord]: ...

    @abstractmethod
    def fetch_returns(
        self, start: dt.date, end: dt.date
    ) -> list[ReturnRecord]: ...

    @abstractmethod
    def fetch_expenses(
        self, start: dt.date, end: dt.date
    ) -> list[ExpenseRecord]: ...

    def fetch_receipts(
        self, start: dt.date, end: dt.date
    ) -> list[ReceiptRecord]:
        """Marketplaces do not know purchase prices; only demo does."""
        return []
