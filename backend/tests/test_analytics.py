import pytest

from app import analytics
from app import repository as repo


def test_assignment_totals(conn):
    kpi = analytics.summary(conn)["kpi"]
    assert kpi["revenue"] == 6900
    assert kpi["cogs"] == 4000
    assert kpi["expenses"] == 1290
    assert kpi["profit"] == 1610
    assert kpi["margin"] == pytest.approx(23.33, abs=0.01)
    assert kpi["stock_units"] == 4
    assert kpi["stock_value"] == 1000 + 3 * 600


def test_per_sale_fifo_cost(conn):
    cogs = {
        (x["marketplace"], x["product"]): x["cogs"]
        for x in analytics.sale_lines(conn)
    }
    assert cogs[("ozon", "Товар А")] == 1800
    assert cogs[("wb", "Товар А")] == 1000
    assert cogs[("ozon", "Товар Б")] == 1200


def test_period_filter_keeps_fifo_history(conn):
    only_wb_day = analytics.summary(conn, "2026-12-06", "2026-12-06")
    assert only_wb_day["kpi"]["revenue"] == 1500
    assert only_wb_day["kpi"]["cogs"] == 1000  # lot of the 03.12


def test_new_receipt_and_sale_are_recalculated(conn):
    pid = repo.find_product_by_sku(conn, "B")
    repo.save_receipt(conn, "2026-12-08", pid, 4, 700)
    repo.save_sale(conn, "wb", "2026-12-09", pid, 4, 1300)
    conn.commit()
    kpi = analytics.summary(conn)["kpi"]
    assert kpi["revenue"] == 6900 + 4 * 1300
    # 3 old units at 600 + 1 new unit at 700
    assert kpi["cogs"] == 4000 + 3 * 600 + 700
    assert kpi["stock_value"] == 1000 + 3 * 700


def test_sql_report_matches_python_engine(conn):
    by_sql = {
        (r["product"], r["marketplace"]): r
        for r in analytics.sql_report(conn)
    }
    for line in analytics.sale_lines(conn):
        row = by_sql[(line["product"], line["marketplace"])]
        assert row["cogs"] == line["cogs"]
        assert row["profit"] == line["profit"]
