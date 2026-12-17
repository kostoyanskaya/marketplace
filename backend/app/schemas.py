from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel, Field


class ProductIn(BaseModel):
    sku: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)


class ReceiptIn(BaseModel):
    date: dt.date
    product_id: int
    qty: int = Field(gt=0)
    unit_cost: float = Field(ge=0)
    supplier: str | None = None


class SaleIn(BaseModel):
    date: dt.date
    marketplace: Literal["ozon", "wb"]
    product_id: int
    qty: int = Field(gt=0)
    price: float = Field(ge=0)
    commission: float = Field(default=0, ge=0)
    logistics: float = Field(default=0, ge=0)
    advertising: float = Field(default=0, ge=0)


class SyncIn(BaseModel):
    days: int | None = Field(default=None, ge=1, le=365)
