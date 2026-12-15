from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query

from src.data_loader import load_drivers, load_trucks
from src.database import (
    get_connection, initialize_database, get_fleet,
    save_assignment, list_assignments, get_assignment
)
from src.routing import find_best_pair
from src.schemas import OrderRequest, BatchOrderRequest
import json


@asynccontextmanager
async def lifespan(app: FastAPI):
    drivers, _ = load_drivers()
    trucks, _ = load_trucks()
    initialize_database(drivers, trucks)
    yield


app = FastAPI(title="Order Routing API", version="1.0.0", lifespan=lifespan)


def format_assignment(row):
    return {
        "order_id": row["order_id"],
        "status": row["status"],
        "driver_id": row["driver_id"],
        "truck_id": row["truck_id"],
        "order": json.loads(row["order_data"]),
        "trip": json.loads(row["trip_data"]),
        "reason": row["reason"],
    }


def route_order(order):
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute(
            "SELECT * FROM assignments WHERE order_id = ?",
            (order["order_id"],)
        ).fetchone()

        if existing:
            return {
                "success": True,
                "idempotent": True,
                "assignment": format_assignment(dict(existing))
            }

        drivers = [json.loads(r["data"]) for r in conn.execute("SELECT * FROM drivers")]
        trucks = [json.loads(r["data"]) for r in conn.execute("SELECT * FROM trucks")]

        busy = conn.execute(
            "SELECT driver_id, truck_id FROM assignments WHERE status = 'open'"
        ).fetchall()

        assigned_drivers = {r["driver_id"] for r in busy}
        assigned_trucks = {r["truck_id"] for r in busy}

        result = find_best_pair(
            drivers, trucks, order, assigned_drivers, assigned_trucks
        )

        if not result["success"]:
            return {
                "success": False,
                "order_id": order["order_id"],
                "message": result["message"],
                "reasons": result["reasons"]
            }

        save_assignment(
            conn, order, result["driver"], result["truck"],
            result["trip"], result["reason"]
        )

        return {
            "success": True,
            "idempotent": False,
            "assignment": {
                "order_id": order["order_id"],
                "status": "open",
                "driver": result["driver"],
                "truck": result["truck"],
                "trip": result["trip"],
                "reason": result["reason"]
            }
        }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/drivers")
def drivers(available_only: bool = Query(False)):
    fleet_drivers, _, assignments = get_fleet()
    busy = {a["driver_id"] for a in assignments}

    if available_only:
        fleet_drivers = [
            d for d in fleet_drivers
            if d["on_duty"] and d["driver_id"] not in busy
        ]

    return {"count": len(fleet_drivers), "drivers": fleet_drivers}


@app.get("/trucks")
def trucks(available_only: bool = Query(False)):
    _, fleet_trucks, assignments = get_fleet()
    busy = {a["truck_id"] for a in assignments}

    if available_only:
        fleet_trucks = [
            t for t in fleet_trucks
            if t["status"] == "available" and t["truck_id"] not in busy
        ]

    return {"count": len(fleet_trucks), "trucks": fleet_trucks}


@app.post("/orders/route")
def route_single(order: OrderRequest):
    return route_order(order.model_dump())


@app.post("/orders/route-batch")
def route_batch(request: BatchOrderRequest):
    orders = [o.model_dump() for o in request.orders]
    orders.sort(key=lambda o: (
        o["priority"] != "express",
        not o["hazmat"],
        not o["temp_controlled"],
        -o["weight_kg"],
        -o["volume_m3"]
    ))

    results = [route_order(order) for order in orders]

    return {
        "total": len(results),
        "routed": sum(r["success"] for r in results),
        "unrouted": sum(not r["success"] for r in results),
        "results": results
    }


@app.get("/assignments")
def assignments():
    rows = list_assignments()
    return {
        "count": len(rows),
        "assignments": [format_assignment(row) for row in rows]
    }


@app.get("/assignments/{order_id}")
def assignment_detail(order_id: str):
    row = get_assignment(order_id)
    if not row:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return format_assignment(row)


@app.delete("/assignments/{order_id}")
def cancel_assignment(order_id: str):
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM assignments WHERE order_id = ?", (order_id,)
        ).fetchone()

        if not row:
            raise HTTPException(status_code=404, detail="Assignment not found")
        if row["status"] != "open":
            raise HTTPException(status_code=409, detail="Assignment is not open")

        conn.execute(
            "UPDATE assignments SET status = 'cancelled' WHERE order_id = ?",
            (order_id,)
        )

    return {"message": "Assignment cancelled", "order_id": order_id}


@app.post("/assignments/{order_id}/complete")
def complete_assignment(order_id: str):
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM assignments WHERE order_id = ?", (order_id,)
        ).fetchone()

        if not row:
            raise HTTPException(status_code=404, detail="Assignment not found")
        if row["status"] != "open":
            raise HTTPException(status_code=409, detail="Assignment is not open")

        driver_row = conn.execute(
            "SELECT data FROM drivers WHERE driver_id = ?", (row["driver_id"],)
        ).fetchone()

        driver = json.loads(driver_row["data"])
        trip = json.loads(row["trip_data"])
        driver["hours_driven_today"] += trip["estimated_hours"]

        conn.execute(
            "UPDATE drivers SET data = ? WHERE driver_id = ?",
            (json.dumps(driver), row["driver_id"])
        )
        conn.execute(
            "UPDATE assignments SET status = 'completed' WHERE order_id = ?",
            (order_id,)
        )

    return {
        "message": "Delivery completed",
        "order_id": order_id,
        "hours_driven_today": round(driver["hours_driven_today"], 2)
    }
