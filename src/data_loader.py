import csv
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def parse_bool(value):
    value = str(value).strip().lower()
    if value not in ("true", "false"):
        raise ValueError(f"Invalid boolean: {value}")
    return value == "true"


def load_csv(filename):
    path = DATA_DIR / filename
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def load_drivers():
    drivers = []
    rejected = []
    seen = set()

    for row in load_csv("drivers.csv"):
        try:
            driver_id = row["driver_id"].strip()

            if not driver_id or driver_id in seen:
                raise ValueError("Missing or duplicate driver ID")

            driver = {
                "driver_id": driver_id,
                "name": row["name"].strip(),
                "licence_class": row["licence_class"].strip().upper(),
                "hazmat_certified": parse_bool(row["hazmat_certified"]),
                "depot": row["depot"].strip().upper(),
                "hours_driven_today": float(row["hours_driven_today"]),
                "on_duty": parse_bool(row["on_duty"]),
                "rating": float(row["rating"]),
            }

            if driver["licence_class"] not in ("LMV", "HMV"):
                raise ValueError("Invalid licence class")
            if driver["depot"] not in ("DEL", "BOM", "BLR", "HYD"):
                raise ValueError("Invalid depot")
            if not 0 <= driver["hours_driven_today"] <= 9:
                raise ValueError("Invalid driving hours")
            if not 1 <= driver["rating"] <= 5:
                raise ValueError("Invalid driver rating")

            drivers.append(driver)
            seen.add(driver_id)

        except (ValueError, KeyError) as exc:
            rejected.append({
                "record": row.get("driver_id", "unknown"),
                "reason": str(exc),
            })

    return drivers, rejected


def load_trucks():
    trucks = []
    rejected = []
    seen = set()

    for row in load_csv("trucks.csv"):
        try:
            truck_id = row["truck_id"].strip()

            if not truck_id or truck_id in seen:
                raise ValueError("Missing or duplicate truck ID")

            truck = {
                "truck_id": truck_id,
                "type": row["type"].strip(),
                "capacity_kg": float(row["capacity_kg"]),
                "capacity_m3": float(row["capacity_m3"]),
                "gvw_kg": float(row["gvw_kg"]),
                "refrigerated": parse_bool(row["refrigerated"]),
                "hazmat_approved": parse_bool(row["hazmat_approved"]),
                "depot": row["depot"].strip().upper(),
                "status": row["status"].strip().lower(),
            }

            if truck["depot"] not in ("DEL", "BOM", "BLR", "HYD"):
                raise ValueError("Invalid depot")
            if truck["status"] not in ("available", "maintenance"):
                raise ValueError("Invalid truck status")
            if truck["capacity_kg"] <= 0 or truck["capacity_m3"] <= 0:
                raise ValueError("Invalid truck capacity")
            if truck["gvw_kg"] <= 0:
                raise ValueError("Invalid gross vehicle weight")

            trucks.append(truck)
            seen.add(truck_id)

        except (ValueError, KeyError) as exc:
            rejected.append({
                "record": row.get("truck_id", "unknown"),
                "reason": str(exc),
            })

    return trucks, rejected


def load_sample_orders():
    orders = []
    rejected = []
    seen = set()

    for row in load_csv("orders.csv"):
        try:
            order_id = row["order_id"].strip()

            if not order_id or order_id in seen:
                raise ValueError("Missing or duplicate order ID")

            order = {
                "order_id": order_id,
                "customer": row["customer"].strip(),
                "pickup_lat": float(row["pickup_lat"]),
                "pickup_lon": float(row["pickup_lon"]),
                "drop_lat": float(row["drop_lat"]),
                "drop_lon": float(row["drop_lon"]),
                "weight_kg": float(row["weight_kg"]),
                "volume_m3": float(row["volume_m3"]),
                "temp_controlled": parse_bool(row["temp_controlled"]),
                "hazmat": parse_bool(row["hazmat"]),
                "priority": row["priority"].strip().lower(),
            }

            if order["weight_kg"] <= 0 or order["volume_m3"] <= 0:
                raise ValueError("Weight and volume must be greater than zero")
            if order["priority"] not in ("express", "standard"):
                raise ValueError("Invalid priority")
            for field in ("pickup_lat", "drop_lat"):
                if not -90 <= order[field] <= 90:
                    raise ValueError(f"Invalid latitude: {field}")
            for field in ("pickup_lon", "drop_lon"):
                if not -180 <= order[field] <= 180:
                    raise ValueError(f"Invalid longitude: {field}")

            orders.append(order)
            seen.add(order_id)

        except (ValueError, KeyError) as exc:
            rejected.append({
                "record": row.get("order_id", "unknown"),
                "reason": str(exc),
            })

    return orders, rejected
