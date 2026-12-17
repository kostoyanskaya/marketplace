from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from sqlalchemy import text

from . import repository as repo
from .domain import EXPENSE_KINDS
from .fifo import FifoResult, run_fifo

SQL_REPORT = Path(__file__).resolve().parent.parent / "sql"
SUM_FIELDS = ("units", "revenue", "cogs") + EXPENSE_KINDS


def _in_period(day: str, start: str | None, end: str | None) -> bool:
    return (not start or day >= start) and (not end or day <= end)


def _fifo(db, until: str | None = None) -> FifoResult:
    return run_fifo(
        repo.raw_receipts(db),
        repo.raw_sales(db),
        repo.raw_returns(db),
        until,
    )


def _finish(line: dict[str, Any]) -> dict[str, Any]:
    spend = sum(line[k] for k in EXPENSE_KINDS)
    line["expenses"] = round(spend, 2)
    line["profit"] = round(line["revenue"] - line["cogs"] - spend, 2)
    rev = line["revenue"]
    line["margin"] = round(line["profit"] / rev * 100, 2) if rev else 0.0
    return line


def sale_lines(
    db, date_from: str | None = None, date_to: str | None = None
) -> list[dict[str, Any]]:
    """One row per sale with FIFO cost, expenses and profit."""
    fifo = _fifo(db)
    names = {p["id"]: p["name"] for p in repo.list_products(db)}
    spend: dict[int, dict[str, float]] = defaultdict(
        lambda: dict.fromkeys(EXPENSE_KINDS, 0.0)
    )
    for e in repo.raw_expenses(db):
        if e["sale_id"] is not None:
            spend[e["sale_id"]][e["kind"]] += e["amount"]

    lines = []
    for s in repo.raw_sales(db):
        if not _in_period(s["date"], date_from, date_to):
            continue
        cost = fifo.sales[s["id"]]
        net = s["qty"] - cost.returned
        line = {
            "id": s["id"],
            "date": s["date"],
            "marketplace": s["marketplace"],
            "product_id": s["product_id"],
            "product": names[s["product_id"]],
            "qty": s["qty"],
            "returned": cost.returned,
            "units": net,
            "price": s["price"],
            "revenue": round(net * s["price"], 2),
            "cogs": round(cost.cost, 2),
            "shortage": cost.shortage,
            "allocations": [
                {
                    "lot_id": a.lot.id,
                    "receipt_date": a.lot.date,
                    "qty": a.qty,
                    "returned": a.returned,
                    "unit_cost": a.lot.unit_cost,
                }
                for a in cost.allocations
            ],
        }
        for kind in EXPENSE_KINDS:
            line[kind] = round(spend[s["id"]][kind], 2)
        lines.append(_finish(line))
    return lines


def _unlinked_expenses(db, date_from, date_to) -> list[dict]:
    """Expenses with no sale attached, shaped like zero-revenue lines."""
    names = {p["id"]: p["name"] for p in repo.list_products(db)}
    out = []
    for e in repo.raw_expenses(db):
        if e["sale_id"] is not None:
            continue
        if not _in_period(e["date"], date_from, date_to):
            continue
        line = dict.fromkeys(SUM_FIELDS, 0.0)
        line.update(
            id=None,
            date=e["date"],
            marketplace=e["marketplace"],
            product_id=e["product_id"],
            product=names.get(e["product_id"], "Общие расходы"),
        )
        line[e["kind"]] = e["amount"]
        out.append(_finish(line))
    return out


def _totals(lines: list[dict]) -> dict[str, float]:
    total = {f: sum(line[f] for line in lines) for f in SUM_FIELDS}
    total["units"] = int(total["units"])
    return {k: round(v, 2) if k != "units" else v
            for k, v in _finish(total).items()}


def _group(lines: list[dict], key: str, label=None) -> list[dict]:
    groups: dict[Any, list[dict]] = defaultdict(list)
    for line in lines:
        groups[line[key]].append(line)
    rows = []
    for k, items in groups.items():
        row = _totals(items)
        row[key] = k
        if label:
            row["name"] = label(items)
        rows.append(row)
    return sorted(rows, key=lambda r: r["profit"], reverse=True)


def stock_snapshot(db, as_of: str | None = None) -> list[dict]:
    """Remaining FIFO lots per product, valued at purchase cost."""
    fifo = _fifo(db, as_of)
    names = {p["id"]: p["name"] for p in repo.list_products(db)}
    per_product: dict[int, list[dict]] = defaultdict(list)
    for lot in fifo.lots:
        if lot.remaining > 0:
            per_product[lot.product_id].append(
                {
                    "lot_id": lot.id,
                    "date": lot.date,
                    "qty": lot.qty,
                    "remaining": lot.remaining,
                    "unit_cost": lot.unit_cost,
                    "value": round(lot.remaining * lot.unit_cost, 2),
                }
            )
    rows = []
    for pid, lots in per_product.items():
        qty = sum(x["remaining"] for x in lots)
        value = round(sum(x["value"] for x in lots), 2)
        rows.append(
            {
                "product_id": pid,
                "product": names[pid],
                "qty": qty,
                "value": value,
                "avg_cost": round(value / qty, 2) if qty else 0.0,
                "lots": lots,
            }
        )
    return sorted(rows, key=lambda r: r["value"], reverse=True)


def summary(
    db, date_from: str | None = None, date_to: str | None = None
) -> dict[str, Any]:
    lines = sale_lines(db, date_from, date_to)
    extra = _unlinked_expenses(db, date_from, date_to)
    every = lines + extra
    stock = stock_snapshot(db, date_to)
    stock_by_product = {s["product_id"]: s for s in stock}

    kpi = _totals(every)
    kpi["orders"] = len(lines)
    kpi["unallocated"] = round(sum(e["expenses"] for e in extra), 2)
    kpi["stock_value"] = round(sum(s["value"] for s in stock), 2)
    kpi["stock_units"] = sum(s["qty"] for s in stock)
    kpi["shortage_units"] = sum(line["shortage"] for line in lines)

    products = _group(
        every, "product_id", lambda items: items[0]["product"]
    )
    for row in products:
        held = stock_by_product.get(row["product_id"], {})
        row["stock_qty"] = held.get("qty", 0)
        row["stock_value"] = held.get("value", 0.0)

    daily = sorted(_group(every, "date"), key=lambda r: r["date"])
    return {
        "period": {"date_from": date_from, "date_to": date_to},
        "kpi": kpi,
        "by_product": products,
        "by_marketplace": _group(every, "marketplace"),
        "daily": [
            {"date": d["date"], "revenue": d["revenue"],
             "profit": d["profit"]}
            for d in daily
        ],
    }


def sql_report(
    db, date_from: str | None = None, date_to: str | None = None
) -> list[dict]:
    query = (SQL_REPORT / "fifo_report.sql").read_text(encoding="utf-8")
    params = {"date_from": date_from, "date_to": date_to}
    return [dict(r) for r in db.execute(text(query), params).mappings()]
