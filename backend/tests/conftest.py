import pytest
from fastapi.testclient import TestClient

from app.db import connect, init_db
from app.main import create_app
from app.seed import seed_sample


@pytest.fixture
def conn():
    connection = connect(":memory:")
    init_db(connection)
    seed_sample(connection)
    yield connection
    connection.close()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    for name in ("OZON_CLIENT_ID", "OZON_API_KEY", "WB_TOKEN"):
        monkeypatch.setenv(name, "")
    with TestClient(create_app()) as test_client:
        yield test_client
