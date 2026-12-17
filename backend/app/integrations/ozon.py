"""Ozon Seller API adapter (https://docs.ozon.ru/api/seller/).

Sales and commission come from the posting lists with financial data
(FBO: /v2/posting/fbo/list, FBS: /v3/posting/fbs/list). The old
/v3/finance/transaction/list was switched off by Ozon in Sept 2026.
Logistics and advertising live in the new /v1/finance/accrual/*
methods; wiring them is the documented extension point in
fetch_expenses.
"""
from __future__ import annotations

import datetime as dt
from typing import Any, Iterator

import httpx

from .base import (
    ExpenseRecord,
    MarketplaceClient,
    ReturnRecord,
    SaleRecord,
)

PAGE = 1000


def _stamp(day: dt.date, end: bool = False) -> str:
    return f"{day.isoformat()}T{'23:59:59' if end else '00:00:00'}.000Z"


class OzonClient(MarketplaceClient):
    code = "ozon"
    live = True
    base_url = "https://api-seller.ozon.ru"

    def __init__(
        self,
        client_id: str,
        api_key: str,
        http: httpx.Client | None = None,
    ) -> None:
        self._http = http or httpx.Client(timeout=60)
        self._headers = {"Client-Id": client_id, "Api-Key": api_key}
        self._cache: dict[tuple, list[dict]] = {}

    def _post(self, path: str, body: dict) -> dict[str, Any]:
        resp = self._http.post(
            self.base_url + path, json=body, headers=self._headers
        )
        resp.raise_for_status()
        return resp.json()

    # ---- postings ----------------------------------------------------
    def _filter(self, start: dt.date, end: dt.date) -> dict:
        return {
            "since": _stamp(start),
            "to": _stamp(end, end=True),
            "status": "delivered",
        }

    def _fbo(self, start: dt.date, end: dt.date) -> Iterator[dict]:
        offset = 0
        while True:
            body = {
                "dir": "ASC",
                "filter": self._filter(start, end),
                "limit": PAGE,
                "offset": offset,
                "with": {"financial_data": True},
            }
            page = self._post("/v2/posting/fbo/list", body)["result"] or []
            yield from page
            if len(page) < PAGE:
                return
            offset += PAGE

    def _fbs(self, start: dt.date, end: dt.date) -> Iterator[dict]:
        offset = 0
        while True:
            body = {
                "dir": "ASC",
                "filter": self._filter(start, end),
                "limit": PAGE,
                "offset": offset,
                "with": {"financial_data": True},
            }
            result = self._post("/v3/posting/fbs/list", body)["result"]
            yield from result.get("postings") or []
            if not result.get("has_next"):
                return
            offset += PAGE

    def _postings(self, start: dt.date, end: dt.date) -> list[dict]:
        key = (start, end)
        if key not in self._cache:
            self._cache[key] = [*self._fbo(start, end), *self._fbs(start, end)]
        return self._cache[key]

    @staticmethod
    def _items(posting: dict) -> Iterator[dict]:
        fin = (posting.get("financial_data") or {}).get("products") or []
        day = (posting.get("in_process_at") or "")[:10]
        day = day or (posting.get("created_at") or "")[:10]
        for idx, item in enumerate(posting.get("products") or []):
            sku = str(item["sku"])
            commission = 0.0
            if idx < len(fin):
                commission = abs(float(fin[idx].get("commission_amount", 0)))
            yield {
                "ext": f"{posting['posting_number']}:{sku}",
                "date": day,
                "sku": sku,
                "name": item.get("name") or sku,
                "qty": int(item.get("quantity") or 1),
                "price": float(item.get("price") or 0),
                "commission": commission,
            }

    # ---- MarketplaceClient ------------------------------------------
    def fetch_sales(self, start, end) -> list[SaleRecord]:
        return [
            SaleRecord(
                i["ext"], i["date"], i["sku"], i["name"], i["qty"], i["price"]
            )
            for p in self._postings(start, end)
            for i in self._items(p)
            if i["date"]
        ]

    def fetch_expenses(self, start, end) -> list[ExpenseRecord]:
        records = [
            ExpenseRecord(
                f"{i['ext']}:commission",
                i["date"],
                "commission",
                i["commission"],
                sale_external_id=i["ext"],
                product_ref=i["sku"],
            )
            for p in self._postings(start, end)
            for i in self._items(p)
            if i["date"] and i["commission"] > 0
        ]
        # Extension point: add logistics / advertising rows here from
        # /v1/finance/accrual/by-day once the account is connected.
        return records

    def fetch_returns(self, start, end) -> list[ReturnRecord]:
        records: list[ReturnRecord] = []
        last_id = 0
        window = {"time_from": _stamp(start), "time_to": _stamp(end, True)}
        while True:
            body = {
                "filter": {"logistic_return_date": window},
                "limit": 500,
                "last_id": last_id,
            }
            data = self._post("/v1/returns/list", body)
            items = data.get("returns") or []
            for ret in items:
                logistic = ret.get("logistic") or {}
                moment = logistic.get("final_moment") or logistic.get(
                    "technical_return_moment"
                )
                product = ret.get("product") or {}
                if not moment or not product.get("sku"):
                    continue
                sale_ext = f"{ret['posting_number']}:{product['sku']}"
                records.append(
                    ReturnRecord(
                        f"ozon-ret-{ret['id']}",
                        moment[:10],
                        sale_ext,
                        int(product.get("quantity") or 1),
                    )
                )
            if not data.get("has_next") or not items:
                return records
            last_id = items[-1]["id"]
