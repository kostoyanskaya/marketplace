def test_add_sale_updates_summary(client):
    before = client.get("/api/summary").json()["kpi"]
    products = client.get("/api/products").json()
    pid = next(p["id"] for p in products if p["sku"] == "B")
    resp = client.post("/api/sales", json={
        "date": "2026-12-10", "marketplace": "wb", "product_id": pid,
        "qty": 1, "price": 1000, "commission": 100,
    })
    assert resp.status_code == 201
    after = client.get("/api/summary").json()["kpi"]
    assert after["revenue"] == before["revenue"] + 1000
    assert after["profit"] == before["profit"] + 1000 - 600 - 100


def test_validation_rejects_bad_input(client):
    resp = client.post("/api/receipts", json={
        "date": "2026-12-01", "product_id": 999, "qty": 1,
        "unit_cost": 10,
    })
    assert resp.status_code == 404
    resp = client.post("/api/sales", json={
        "date": "2026-12-01", "marketplace": "wb", "product_id": 1,
        "qty": 0, "price": 1,
    })
    assert resp.status_code == 422


def test_demo_sync_without_tokens_is_idempotent(client):
    meta = client.get("/api/meta").json()
    assert meta["modes"] == {"ozon": "demo", "wb": "demo"}
    first = client.post("/api/sync", json={"days": 14}).json()
    assert all(r["status"] == "ok" and r["mode"] == "demo" for r in first)
    count = len(client.get("/api/sales").json())
    client.post("/api/sync", json={"days": 14})
    assert len(client.get("/api/sales").json()) == count
    assert count > 3
