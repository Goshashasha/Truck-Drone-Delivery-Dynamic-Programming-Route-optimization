"""Independent solution replay: assignments, timing and model-specific feasibility."""
from __future__ import annotations

import math
from collections import Counter
import numpy as np
from shapely.geometry import Point
from .models import Instance, Solution


def validate_instance(city, instance: Instance, cfg: dict) -> None:
    """Verify stored coordinates and every matrix arc against saved road geometry."""
    from .geo import attach_access
    graph, access_nodes, access_xy = attach_access(city.graph, instance.customer_xy)
    if access_nodes != instance.access_nodes or not np.allclose(access_xy, instance.access_xy, atol=1e-7):
        raise ValueError("Saved road access points do not match road projections")
    buildings = {b["osm_id"]: b["polygon"] for b in city.buildings}
    if len({c["building_id"] for c in instance.customers}) != instance.n:
        raise ValueError("Repeated customer building")
    for customer in instance.customers:
        if not buildings[customer["building_id"]].contains(Point(customer["xy"])):
            raise ValueError("Customer outside its building")
    if not np.all(np.isfinite(instance.truck_s)) or np.any(instance.truck_s < 0):
        raise ValueError("Invalid road-time matrix")
    if not np.allclose(instance.truck_s, instance.truck_s.T, atol=1e-7):
        raise ValueError("Road graph must ignore one-way directions")
    truck_speed = cfg["vehicles"]["truck_speed_kmh"]/3.6
    drone_speed = cfg["vehicles"]["drone_speed_kmh"]/3.6
    for i in range(instance.n+1):
        for j in range(instance.n+1):
            path = instance.road_paths[f"{i},{j}"]
            if path[0] != access_nodes[i] or path[-1] != access_nodes[j]:
                raise ValueError("Road path has wrong endpoints")
            length = 0.
            for u, v in zip(path, path[1:]):
                if not graph.has_edge(u, v):
                    raise ValueError("Truck route contains a segment outside actual roads")
                length += graph[u][v]["length"]
            if not math.isclose(length/truck_speed, instance.truck_s[i, j], abs_tol=1e-6):
                raise ValueError("Road path length disagrees with travel-time matrix")
            out = np.linalg.norm(np.subtract(instance.access_xy[i], instance.customer_xy[j]))/drone_speed
            inward = np.linalg.norm(np.subtract(instance.customer_xy[i], instance.access_xy[j]))/drone_speed
            if not math.isclose(out, instance.drone_out_s[i, j], abs_tol=1e-6) or not math.isclose(inward, instance.drone_in_s[i, j], abs_tol=1e-6):
                raise ValueError("Drone matrix does not match metric straight-line distances")


def replay(instance: Instance, solution: Solution, endurance: float) -> list[dict]:
    """Recalculate the complete timeline without using solver objective tables."""
    seen, current, clock, timeline = [], 0, 0., []
    drone_served = set()
    for move in solution.moves:
        if len(move.truck) < 2 or move.truck[0] != current:
            raise ValueError("Discontinuous or empty truck move")
        if any(type(node) is not int or not 0 <= node <= instance.n for node in move.truck):
            raise ValueError("Invalid truck node")
        if 0 in move.truck[1:-1]:
            raise ValueError("Intermediate depot visit")
        truck_time = sum(float(instance.truck_s[i, j]) for i, j in zip(move.truck, move.truck[1:]))
        if not math.isfinite(truck_time) or truck_time < 0:
            raise ValueError("Invalid truck travel time")
        seen.extend(k for k in move.truck[1:] if k)
        flight, launch, recovery = 0., 0., 0.
        if move.drone_customer is not None:
            j = move.drone_customer
            if j not in range(1, instance.n+1) or j in move.truck:
                raise ValueError("Invalid or duplicate drone customer")
            if solution.scenario == "truck_only":
                raise ValueError("Drone used in truck-only solution")
            if solution.scenario.startswith("simple_dp") and move.truck[-1] == 0:
                raise ValueError("Student model forbids drone recovery at depot")
            if solution.scenario == "article" and not instance.customers[j-1]["drone_eligible"]:
                raise ValueError("Article drone customer is ineligible")
            launch, recovery = move.launch_s, move.recovery_s
            if min(launch, recovery) < 0 or not all(math.isfinite(t) for t in [launch, recovery]):
                raise ValueError("Invalid handling time")
            flight = instance.flight(move.truck[0], j, move.truck[-1])
            endurance_used = max(truck_time, flight) + (recovery if solution.scenario == "article" else 0.)
            if endurance_used > endurance + 1e-6:
                raise ValueError(f"Endurance violated: {endurance_used} > {endurance}")
            seen.append(j)
            drone_served.add(j)
        elif move.launch_s or move.recovery_s:
            raise ValueError("Handling time without a drone sortie")
        duration = launch + max(truck_time, flight) + recovery
        arrivals = []
        t = clock + launch
        for i, k in zip(move.truck, move.truck[1:]):
            t += float(instance.truck_s[i, k])
            arrivals.append({"node": k, "arrival_s": t})
        timeline.append({"truck": move.truck, "drone_customer": move.drone_customer,
                         "start_s": clock, "launch_s": launch, "recovery_s": recovery,
                         "truck_travel_s": truck_time, "drone_flight_s": flight,
                         "truck_wait_s": max(0., flight-truck_time) if move.drone_customer else 0.,
                         "drone_wait_s": max(0., truck_time-flight) if move.drone_customer else 0.,
                         "end_s": clock+duration, "truck_arrivals": arrivals})
        current, clock = move.truck[-1], clock+duration
        if current == 0 and move is not solution.moves[-1]:
            raise ValueError("Depot return before last move")
    counts = Counter(seen)
    if current != 0 or counts != Counter(range(1, instance.n+1)):
        raise ValueError(f"Not every customer served exactly once: {counts}")
    if not math.isclose(clock, solution.completion_s, rel_tol=1e-9, abs_tol=1e-6):
        raise ValueError(f"Objective disagrees with replay: {solution.completion_s} vs {clock}")
    solution.metadata["timeline"] = timeline
    solution.metadata["assignments"] = {str(j): "drone" if j in drone_served else "truck" for j in range(1, instance.n+1)}
    return timeline
