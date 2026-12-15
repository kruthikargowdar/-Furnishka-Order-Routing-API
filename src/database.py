import sqlite3
import json
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "routing.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(drivers, trucks):
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS drivers (
                driver_id TEXT PRIMARY KEY,
                data TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS trucks (
                truck_id TEXT PRIMARY KEY,
                data TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS assignments (
                order_id TEXT PRIMARY KEY,
                order_data TEXT NOT NULL,
                driver_id TEXT NOT NULL,
                truck_id TEXT NOT NULL,
                trip_data TEXT NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        if conn.execute("SELECT COUNT(*) FROM drivers").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO drivers VALUES (?, ?)",
                [(d["driver_id"], json.dumps(d)) for d in drivers]
            )

        if conn.execute("SELECT COUNT(*) FROM trucks").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO trucks VALUES (?, ?)",
                [(t["truck_id"], json.dumps(t)) for t in trucks]
            )


def get_fleet():
    with get_connection() as conn:
        drivers = [
            json.loads(row["data"])
            for row in conn.execute("SELECT * FROM drivers")
        ]

        trucks = [
            json.loads(row["data"])
            for row in conn.execute("SELECT * FROM trucks")
        ]

        assignments = [
            dict(row)
            for row in conn.execute(
                "SELECT * FROM assignments WHERE status = 'open'"
            )
        ]

    return drivers, trucks, assignments


def save_assignment(conn, order, driver, truck, trip, reason):
    conn.execute("""
        INSERT INTO assignments
        (order_id, order_data, driver_id, truck_id, trip_data, reason)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        order["order_id"],
        json.dumps(order),
        driver["driver_id"],
        truck["truck_id"],
        json.dumps(trip),
        reason,
    ))


def list_assignments():
    with get_connection() as conn:
        return [
            dict(row)
            for row in conn.execute(
                "SELECT * FROM assignments ORDER BY created_at DESC"
            )
        ]


def get_assignment(order_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM assignments WHERE order_id = ?",
            (order_id,)
        ).fetchone()

        return dict(row) if row else None
