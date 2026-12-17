"""Wildberries adapter: sales report by realization (statistics API).

GET /api/v5/supplier/reportDetailByPeriod returns one row per
operation (sale, return, logistics, deductions). It is paginated with
the rrdid cursor and is rate limited (HTTP 429).
"""
from __future__ import annotations

import datetime as dt
import time
from typing import Any

import httpx

from .base import (
    ExpenseRecord,
    MarketplaceClient,
    ReturnRecord,
    SaleRecord,
)

URL = "https://statistics-api.wildberries.ru"
REPORT = "/api/v5/supplier/reportDetailByPeriod"
LIMIT = 100000


class WildberriesClient(MarketplaceClient):
    code = "wb"
    live = True

    def __init__(
        self, token: str, http: httpx.Client | None = None
    ) -> None:
        self._http = http or httpx.Client(timeout=120)
        self._headers = {"Authorization": token}
        self._cache: dict[tuple, list[dict]] = {}

    def _get(self, params: dict) -> list[dict[str, Any]]:
        for attempt in range(4):
            resp = self._http.get(
                URL + REPORT, params=params, headers=self._headers
            )
            if resp.status_code == 429:
                time.sleep(20 * (attempt + 1))
                continue
            resp.raise_for_status()
            return resp.json() if resp.content else []
        raise RuntimeError("Wildberries rate limit: retry later")

    def _rows(self, start: dt.date, end: dt.date) -> list[dict]:
        key = (start, end)
        if key in self._cache:
            return self._cache[key]
        rows: list[dict] = []
        cursor = 0
        while True:
            page = self._get(
                {
                    "dateFrom": start.isoformat(),
                    "dateTo": end.isoformat(),
                    "limit": LIMIT,
                    "rrdid": cursor,
                    "period": "daily",
                }
            )
            if not page:
                break
            rows.extend(page)
            cursor = page[-1]["rrd_id"]
        self._cache[key] = rows
        return rows

    @staticmethod
    def _ext(row: dict) -> str:
        return str(row.get("srid") or row["rrd_id"])

    @staticmethod
    def _day(row: dict) -> str:
        return (row.get("sale_dt") or row.get("rr_dt") or "")[:10]

    def fetch_sales(self, start, end) -> list[SaleRecord]:
        out = []
        for r in self._rows(start, end):
            if r.get("supplier_oper_name") != "Продажа":
                continue
            name = f"{r.get('subject_name', '')} {r.get('sa_name', '')}"
            out.append(
                SaleRecord(
                    self._ext(r),
                    self._day(r),
                    str(r["nm_id"]),
                    name.strip() or str(r["nm_id"]),
                    int(r.get("quantity") or 1),
                    float(r.get("retail_price_withdisc_rub") or 0),
                )
            )
        return out

    def fetch_returns(self, start, end) -> list[ReturnRecord]:
        return [
            ReturnRecord(
                f"wb-ret-{r['rrd_id']}",
                (r.get("rr_dt") or "")[:10],
                self._ext(r),
                int(r.get("quantity") or 1),
            )
            for r in self._rows(start, end)
            if r.get("supplier_oper_name") == "Возврат" and r.get("srid")
        ]

    def fetch_expenses(self, start, end) -> list[ExpenseRecord]:
        out = []
        for row in self._rows(start, end):
            oper = row.get("supplier_oper_name")
            if oper == "Продажа":
                gross = float(row.get("retail_price_withdisc_rub") or 0)
                gross *= int(row.get("quantity") or 1)
                fee = gross - float(row.get("ppvz_for_pay") or 0)
                out.append(self._expense(row, "commission", fee, True))
            elif oper == "Логистика":
                fee = float(row.get("delivery_rub") or 0)
                out.append(self._expense(row, "logistics", fee, True))
            elif float(row.get("deduction") or 0) > 0:
                promo = "Продвижение" in (row.get("bonus_type_name") or "")
                kind = "advertising" if promo else "other"
                fee = float(row["deduction"])
                out.append(self._expense(row, kind, fee, False))
            elif float(row.get("storage_fee") or 0) > 0:
                fee = float(row["storage_fee"])
                out.append(self._expense(row, "other", fee, False))
        return [e for e in out if e.amount > 0 and e.date]

    def _expense(
        self, row: dict, kind: str, amount: float, linked: bool
    ) -> ExpenseRecord:
        sale_ext = self._ext(row) if linked and row.get("srid") else None
        ref = str(row["nm_id"]) if row.get("nm_id") else None
        return ExpenseRecord(
            f"{row['rrd_id']}:{kind}",
            self._day(row),
            kind,
            round(amount, 2),
            sale_external_id=sale_ext,
            product_ref=ref,
        )
