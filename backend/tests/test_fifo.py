from app.fifo import run_fifo


def lot(id_, date, qty, cost, product=1):
    return {"id": id_, "date": date, "product_id": product,
            "qty": qty, "unit_cost": cost}


def sale(id_, date, qty, product=1):
    return {"id": id_, "date": date, "product_id": product, "qty": qty}


def test_sale_spans_several_lots_in_purchase_order():
    receipts = [lot(1, "2026-12-01", 1, 800), lot(2, "2026-12-03", 3, 1000)]
    sales = [sale(1, "2026-12-05", 2), sale(2, "2026-12-06", 1)]
    result = run_fifo(receipts, sales, [])
    assert result.sales[1].cost == 800 + 1000
    assert result.sales[2].cost == 1000
    assert sum(x.remaining for x in result.lots) == 1


def test_late_receipt_changes_cost_of_earlier_sale():
    """Back-dated data: a cheaper lot appearing later re-prices FIFO."""
    sales = [sale(1, "2026-12-05", 1)]
    expensive = [lot(1, "2026-12-03", 1, 1000)]
    assert run_fifo(expensive, sales, []).sales[1].cost == 1000
    backdated = expensive + [lot(2, "2026-12-01", 1, 800)]
    assert run_fifo(backdated, sales, []).sales[1].cost == 800


def test_return_goes_back_to_original_lot():
    receipts = [lot(1, "2026-12-01", 2, 100), lot(2, "2026-12-02", 2, 200)]
    sales = [sale(1, "2026-12-03", 3)]
    returns = [{"id": 1, "date": "2026-12-04", "sale_id": 1, "qty": 1}]
    result = run_fifo(receipts, sales, returns)
    assert result.sales[1].cost == 200
    assert result.sales[1].returned == 1
    assert [x.remaining for x in result.lots] == [0, 1 + 1]


def test_shortage_is_reported_not_hidden():
    result = run_fifo([lot(1, "2026-12-01", 1, 50)],
                      [sale(1, "2026-12-02", 3)], [])
    assert result.sales[1].shortage == 2
    assert result.sales[1].cost == 50
