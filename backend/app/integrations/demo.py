"""Demo marketplace: deterministic random data, no tokens needed.

Used automatically when API credentials are not configured. Data is
generated from a seed built out of (marketplace, day, product), so a
repeated sync produces identical external ids and is idempotent.
"""
from __future__ import annotations

import datetime as dt
import random

from .base import (
    ExpenseRecord,
    MarketplaceClient,
    ReceiptRecord,
    ReturnRecord,
    SaleRecord,
)

CATALOG = [
    {"sku": "DEMO-HEADSET", "name": "Наушники беспроводные",
     "ozon": "3001", "wb": "4001", "cost": 1450, "price": 2890},
    {"sku": "DEMO-LAMP", "name": "Лампа настольная LED",
     "ozon": "3002", "wb": "4002", "cost": 620, "price": 1490},
    {"sku": "DEMO-BOTTLE", "name": "Термобутылка 750 мл",
     "ozon": "3003", "wb": "4003", "cost": 380, "price": 990},
    {"sku": "DEMO-MOUSE", "name": "Мышь игровая",
     "ozon": "3004", "wb": "4004", "cost": 900, "price": 1990},
]


def _days(start: dt.date, end: dt.date):
    for offset in range((end - start).days + 1):
        yield start + dt.timedelta(days=offset)


class DemoClient(MarketplaceClient):
    live = False

    def __init__(self, code: str) -> None:
        self.code = code

    def _generate(self, start: dt.date, end: dt.date):
        sales, returns, expenses = [], [], []
        for day in _days(start, end):
            for item in CATALOG:
                rng = random.Random(f"{self.code}:{day}:{item['sku']}")
                qty = rng.choice([0, 0, 1, 1, 2, 3])
                if not qty:
                    continue
                ref = item[self.code]
                price = round(item["price"] * rng.uniform(0.92, 1.08))
                ext = f"demo-{self.code}-{day}-{item['sku']}"
                iso = day.isoformat()
                sales.append(
                    SaleRecord(ext, iso, ref, item["name"], qty, price)
                )
                revenue = qty * price
                costs = {
                    "commission": revenue * rng.uniform(0.12, 0.20),
                    "logistics": qty * rng.randint(60, 120),
                    "advertising": revenue * rng.uniform(0.0, 0.08),
                }
                for kind, amount in costs.items():
                    expenses.append(
                        ExpenseRecord(
                            f"{ext}:{kind}", iso, kind, round(amount, 2),
                            sale_external_id=ext, product_ref=ref,
                        )
                    )
                if rng.random() < 0.08:
                    back = min(day + dt.timedelta(days=3), end)
                    returns.append(
                        ReturnRecord(
                            f"{ext}:ret", back.isoformat(), ext, 1
                        )
                    )
        return sales, returns, expenses

    def fetch_sales(self, start, end) -> list[SaleRecord]:
        return self._generate(start, end)[0]

    def fetch_returns(self, start, end) -> list[ReturnRecord]:
        return self._generate(start, end)[1]

    def fetch_expenses(self, start, end) -> list[ExpenseRecord]:
        return self._generate(start, end)[2]

    def fetch_receipts(self, start, end) -> list[ReceiptRecord]:
        """A purchase every 10 days, starting before the first sale."""
        out = []
        day = start - dt.timedelta(days=1)
        batch = 0
        while day <= end:
            for item in CATALOG:
                cost = round(item["cost"] * (1 + 0.03 * (batch % 4)))
                out.append(
                    ReceiptRecord(
                        f"demo-rcpt-{item['sku']}-{day}",
                        day.isoformat(),
                        item[self.code],
                        35,
                        cost,
                    )
                )
            day += dt.timedelta(days=10)
            batch += 1
        return out
