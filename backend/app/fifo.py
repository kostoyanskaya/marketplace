from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

RECEIPT, SALE, RETURN = 0, 1, 2


@dataclass
class Lot:
    id: int
    product_id: int
    date: str
    unit_cost: float
    qty: int
    remaining: int


@dataclass
class Allocation:
    lot: Lot
    qty: int
    returned: int = 0

    @property
    def net_qty(self) -> int:
        return self.qty - self.returned


@dataclass
class SaleCost:
    sale_id: int
    qty: int
    allocations: list[Allocation] = field(default_factory=list)
    shortage: int = 0  # units sold without a covering receipt
    returned: int = 0

    @property
    def cost(self) -> float:
        return sum(a.net_qty * a.lot.unit_cost for a in self.allocations)


@dataclass
class FifoResult:
    sales: dict[int, SaleCost]
    lots: list[Lot]


def run_fifo(
    receipts: Iterable[dict[str, Any]],
    sales: Iterable[dict[str, Any]],
    returns: Iterable[dict[str, Any]],
    until: str | None = None,
) -> FifoResult:
    events = [(r["date"], RECEIPT, r["id"], r) for r in receipts]
    events += [(s["date"], SALE, s["id"], s) for s in sales]
    events += [(r["date"], RETURN, r["id"], r) for r in returns]
    events.sort(key=lambda e: e[:3])

    lots: dict[int, list[Lot]] = {}
    all_lots: list[Lot] = []
    costs: dict[int, SaleCost] = {}

    for date, kind, _, row in events:
        if until and date > until:
            break
        if kind == RECEIPT:
            lot = Lot(
                row["id"], row["product_id"], date,
                row["unit_cost"], row["qty"], row["qty"],
            )
            lots.setdefault(lot.product_id, []).append(lot)
            all_lots.append(lot)
        elif kind == SALE:
            costs[row["id"]] = _consume(row, lots.get(row["product_id"], []))
        else:
            _restore(row, costs.get(row["sale_id"]))
    return FifoResult(costs, all_lots)


def _consume(sale: dict[str, Any], lots: list[Lot]) -> SaleCost:
    result = SaleCost(sale["id"], sale["qty"])
    need = sale["qty"]
    for lot in lots:
        if need == 0:
            break
        take = min(lot.remaining, need)
        if take:
            lot.remaining -= take
            need -= take
            result.allocations.append(Allocation(lot, take))
    result.shortage = need
    return result


def _restore(ret: dict[str, Any], sale: SaleCost | None) -> None:
    if sale is None:
        return
    left = min(ret["qty"], sale.qty - sale.returned)
    sale.returned += left
    for alloc in reversed(sale.allocations):
        back = min(alloc.net_qty, left)
        alloc.returned += back
        alloc.lot.remaining += back
        left -= back
    sale.shortage = max(0, sale.shortage - left)
