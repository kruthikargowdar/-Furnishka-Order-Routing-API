import pytest
from fastapi.testclient import TestClient

from src import database
from src.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database, "DB_PATH", tmp_path / "test_routing.db"
    )

    with TestClient(app) as test_client:
        yield test_client


def sample_order(order_id="API-TEST-001"):
    return {
        "order_id": order_id,
        "customer": "API Test Customer",
        "pickup_lat": 28.6139,
        "pickup_lon": 77.2090,
        "drop_lat": 28.5355,
        "drop_lon": 77.3910,
        "weight_kg": 300,
        "volume_m3": 1.5,
        "temp_controlled": False,
        "hazmat": False,
        "priority": "standard",
    }


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_list_drivers(client):
    response = client.get("/drivers")
    assert response.status_code == 200
    assert response.json()["count"] == 30


def test_list_trucks(client):
    response = client.get("/trucks")
    assert response.status_code == 200
    assert response.json()["count"] == 32


def test_route_single_order(client):
    response = client.post("/orders/route", json=sample_order())
    data = response.json()

    assert response.status_code == 200
    assert data["success"] is True
    assert data["assignment"]["status"] == "open"


def test_route_same_order_is_idempotent(client):
    order = sample_order()
    first = client.post("/orders/route", json=order).json()
    second = client.post("/orders/route", json=order).json()

    assert first["success"] is True
    assert second["success"] is True
    assert second["idempotent"] is True


def test_assignment_retrieval(client):
    client.post("/orders/route", json=sample_order())

    response = client.get("/assignments/API-TEST-001")

    assert response.status_code == 200
    assert response.json()["order_id"] == "API-TEST-001"


def test_list_assignments(client):
    client.post("/orders/route", json=sample_order())

    response = client.get("/assignments")

    assert response.status_code == 200
    assert response.json()["count"] == 1


def test_cancel_assignment(client):
    client.post("/orders/route", json=sample_order())

    response = client.delete("/assignments/API-TEST-001")

    assert response.status_code == 200
    assert response.json()["message"] == "Assignment cancelled"


def test_complete_assignment(client):
    client.post("/orders/route", json=sample_order())

    response = client.post(
        "/assignments/API-TEST-001/complete"
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Delivery completed"

    assignment = client.get(
        "/assignments/API-TEST-001"
    ).json()

    assert assignment["status"] == "completed"


def test_impossible_order(client):
    order = sample_order("API-IMPOSSIBLE")
    order["weight_kg"] = 9000

    response = client.post("/orders/route", json=order)

    assert response.status_code == 200
    assert response.json()["success"] is False


def test_batch_routing(client):
    orders = [
        sample_order("BATCH-API-001"),
        sample_order("BATCH-API-002"),
    ]

    response = client.post(
        "/orders/route-batch",
        json={"orders": orders},
    )

    data = response.json()

    assert response.status_code == 200
    assert data["total"] == 2
    assert data["routed"] == 2


def test_invalid_order_input(client):
    order = sample_order("API-INVALID")
    order["weight_kg"] = 0

    response = client.post("/orders/route", json=order)

    assert response.status_code == 422


def test_missing_assignment(client):
    response = client.get("/assignments/DOES-NOT-EXIST")
    assert response.status_code == 404
