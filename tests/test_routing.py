import pytest

from src.routing import check_pair, find_best_pair, haversine


def make_driver(**overrides):
    driver = {
        "driver_id": "D001",
        "name": "Test Driver",
        "licence_class": "LMV",
        "hazmat_certified": False,
        "depot": "DEL",
        "hours_driven_today": 1.0,
        "on_duty": True,
        "rating": 4.5,
    }
    driver.update(overrides)
    return driver


def make_truck(**overrides):
    truck = {
        "truck_id": "T001",
        "type": "mini",
        "capacity_kg": 750,
        "capacity_m3": 4,
        "gvw_kg": 1800,
        "refrigerated": False,
        "hazmat_approved": False,
        "depot": "DEL",
        "status": "available",
    }
    truck.update(overrides)
    return truck


def make_order(**overrides):
    order = {
        "order_id": "TEST-001",
        "customer": "Test Customer",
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
    order.update(overrides)
    return order


def test_valid_driver_truck_pair():
    reasons, _ = check_pair(make_driver(), make_truck(), make_order())
    assert reasons == []


def test_driver_must_be_on_duty():
    reasons, _ = check_pair(
        make_driver(on_duty=False), make_truck(), make_order()
    )
    assert "Driver is not on duty" in reasons


def test_truck_must_be_available():
    reasons, _ = check_pair(
        make_driver(), make_truck(status="maintenance"), make_order()
    )
    assert "Truck is not available" in reasons


def test_weight_capacity():
    reasons, _ = check_pair(
        make_driver(), make_truck(capacity_kg=200), make_order()
    )
    assert "Truck weight capacity is insufficient" in reasons


def test_volume_capacity():
    reasons, _ = check_pair(
        make_driver(), make_truck(capacity_m3=1), make_order()
    )
    assert "Truck volume capacity is insufficient" in reasons


def test_refrigerated_truck_required():
    reasons, _ = check_pair(
        make_driver(), make_truck(), make_order(temp_controlled=True)
    )
    assert "Refrigerated truck required" in reasons


def test_hazmat_requirements():
    reasons, _ = check_pair(
        make_driver(), make_truck(), make_order(hazmat=True)
    )
    assert "Truck is not hazmat approved" in reasons
    assert "Driver is not hazmat certified" in reasons


def test_hmv_licence_required():
    reasons, _ = check_pair(
        make_driver(licence_class="LMV"),
        make_truck(gvw_kg=8000),
        make_order(),
    )
    assert "HMV licence required for this truck" in reasons


def test_driver_and_truck_same_depot():
    reasons, _ = check_pair(
        make_driver(depot="BOM"), make_truck(depot="DEL"), make_order()
    )
    assert "Driver and truck are at different depots" in reasons


def test_daily_hours_limit():
    reasons, _ = check_pair(
        make_driver(hours_driven_today=8.9),
        make_truck(),
        make_order(),
    )
    assert "Driver would exceed 9 daily driving hours" in reasons


def test_pickup_distance_limit():
    reasons, _ = check_pair(
        make_driver(),
        make_truck(),
        make_order(pickup_lat=30.0, pickup_lon=77.2090),
    )
    assert "Pickup is more than 100 km from depot" in reasons


def test_assigned_driver_cannot_be_reused():
    reasons, _ = check_pair(
        make_driver(),
        make_truck(),
        make_order(),
        assigned_drivers={"D001"},
    )
    assert "Driver already assigned to an open order" in reasons


def test_assigned_truck_cannot_be_reused():
    reasons, _ = check_pair(
        make_driver(),
        make_truck(),
        make_order(),
        assigned_trucks={"T001"},
    )
    assert "Truck already assigned to an open order" in reasons


def test_haversine_distance():
    distance = haversine(28.6139, 77.2090, 28.6139, 77.2090)
    assert distance == pytest.approx(0)


def test_find_best_pair_returns_valid_pair():
    result = find_best_pair(
        [make_driver()],
        [make_truck()],
        make_order(),
    )
    assert result["success"] is True
    assert result["driver"]["driver_id"] == "D001"
    assert result["truck"]["truck_id"] == "T001"


def test_find_best_pair_rejects_impossible_order():
    result = find_best_pair(
        [make_driver()],
        [make_truck()],
        make_order(weight_kg=9000),
    )
    assert result["success"] is False
    assert "Truck weight capacity is insufficient" in result["reasons"]
