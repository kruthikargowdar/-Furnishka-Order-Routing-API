import math


DEPOT_COORDINATES = {
    "DEL": (28.6139, 77.2090),
    "BOM": (19.0760, 72.8777),
    "BLR": (12.9716, 77.5946),
    "HYD": (17.3850, 78.4867),
}

AVERAGE_SPEED_KMPH = 40
HANDLING_HOURS = 0.5
MAX_DAILY_HOURS = 9
MAX_PICKUP_DISTANCE_KM = 100


def haversine(lat1, lon1, lat2, lon2):
    """Calculate straight-line distance between two coordinates in km."""
    radius = 6371

    lat1, lon1, lat2, lon2 = map(
        math.radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * radius * math.asin(math.sqrt(a))


def estimate_trip(depot, order):
    """Calculate trip distance and estimated driving/handling hours."""
    depot_lat, depot_lon = DEPOT_COORDINATES[depot]

    depot_to_pickup = haversine(
        depot_lat, depot_lon,
        order["pickup_lat"], order["pickup_lon"]
    )

    pickup_to_drop = haversine(
        order["pickup_lat"], order["pickup_lon"],
        order["drop_lat"], order["drop_lon"]
    )

    total_distance = depot_to_pickup + pickup_to_drop
    estimated_hours = total_distance / AVERAGE_SPEED_KMPH + HANDLING_HOURS

    return {
        "depot_to_pickup_km": round(depot_to_pickup, 2),
        "pickup_to_drop_km": round(pickup_to_drop, 2),
        "total_distance_km": round(total_distance, 2),
        "estimated_hours": round(estimated_hours, 2),
    }


def check_pair(driver, truck, order, assigned_drivers=None, assigned_trucks=None):
    """Return all reasons why a driver-truck pair is not eligible."""

    assigned_drivers = assigned_drivers or set()
    assigned_trucks = assigned_trucks or set()

    reasons = []

    if driver["driver_id"] in assigned_drivers:
        reasons.append("Driver already assigned to an open order")

    if truck["truck_id"] in assigned_trucks:
        reasons.append("Truck already assigned to an open order")

    if str(driver["on_duty"]).lower() != "true":
        reasons.append("Driver is not on duty")

    if str(truck["status"]).lower() != "available":
        reasons.append("Truck is not available")

    if driver["depot"] != truck["depot"]:
        reasons.append("Driver and truck are at different depots")

    if float(truck["capacity_kg"]) < order["weight_kg"]:
        reasons.append("Truck weight capacity is insufficient")

    if float(truck["capacity_m3"]) < order["volume_m3"]:
        reasons.append("Truck volume capacity is insufficient")

    if order["temp_controlled"] and str(truck["refrigerated"]).lower() != "true":
        reasons.append("Refrigerated truck required")

    if order["hazmat"]:
        if str(truck["hazmat_approved"]).lower() != "true":
            reasons.append("Truck is not hazmat approved")

        if str(driver["hazmat_certified"]).lower() != "true":
            reasons.append("Driver is not hazmat certified")

    if float(truck["gvw_kg"]) > 7500 and driver["licence_class"] != "HMV":
        reasons.append("HMV licence required for this truck")

    trip = estimate_trip(driver["depot"], order)

    if trip["depot_to_pickup_km"] > MAX_PICKUP_DISTANCE_KM:
        reasons.append("Pickup is more than 100 km from depot")

    total_hours = float(driver["hours_driven_today"]) + trip["estimated_hours"]

    if total_hours > MAX_DAILY_HOURS:
        reasons.append("Driver would exceed 9 daily driving hours")

    return reasons, trip


def score_pair(driver, truck, order, trip):
    """
    Lower score is better.

    Express orders prioritise driver rating.
    Smaller suitable trucks are preferred.
    Unnecessary hazmat-certified drivers are conserved.
    """

    capacity_waste = (
        float(truck["capacity_kg"]) / order["weight_kg"]
        + float(truck["capacity_m3"]) / order["volume_m3"]
    )

    hazmat_penalty = (
        0 if order["hazmat"]
        else int(str(driver["hazmat_certified"]).lower() == "true")
    )

    rating_score = -float(driver["rating"])

    if order["priority"] == "express":
        return (
            rating_score,
            capacity_waste,
            hazmat_penalty,
            trip["estimated_hours"],
        )

    return (
        capacity_waste,
        hazmat_penalty,
        rating_score,
        trip["estimated_hours"],
    )


def find_best_pair(drivers, trucks, order,
                   assigned_drivers=None, assigned_trucks=None):
    """Find the highest-quality valid driver and truck combination."""

    candidates = []
    all_reasons = set()

    for driver in drivers:
        for truck in trucks:
            reasons, trip = check_pair(
                driver, truck, order,
                assigned_drivers, assigned_trucks
            )

            if reasons:
                all_reasons.update(reasons)
                continue

            score = score_pair(driver, truck, order, trip)

            candidates.append((score, driver, truck, trip))

    if not candidates:
        return {
            "success": False,
            "message": "No valid driver and truck combination found",
            "reasons": sorted(all_reasons),
        }

    candidates.sort(key=lambda item: item[0])

    _, driver, truck, trip = candidates[0]

    reason = (
        "Selected the best eligible pair based on "
        + ("driver rating for express priority, " if order["priority"] == "express" else "")
        + "truck capacity efficiency, hazmat resource conservation, "
        "and estimated trip duration."
    )

    return {
        "success": True,
        "driver": driver,
        "truck": truck,
        "trip": trip,
        "reason": reason,
    }
