"""Murray–Chu (2015), §3.3 Algorithms 1–5, feasibility-checked adaptation.

See ARTICLE_IMPLEMENTATION.md for source mapping and explicit conventions.
This solver never invokes the student's DP and never claims optimality.
"""
from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from ..models import Instance, Move, Solution

EPS = 1e-8


@dataclass
class Subroute:
    truck: list[int]
    drone: int | None = None


def truck_time(instance: Instance, route: list[int]) -> float:
    return sum(float(instance.truck_s[a, b]) for a, b in zip(route, route[1:]))


def evaluate(instance, subroutes, launch, recovery, endurance):
    """Full physical evaluation used to safeguard the pseudocode's local scores."""
    total = 0.
    for subroute in subroutes:
        road = truck_time(instance, subroute.truck)
        if subroute.drone is None:
            total += road
        else:
            flight = instance.flight(subroute.truck[0], subroute.drone, subroute.truck[-1])
            if max(road, flight) + recovery > endurance + EPS:
                return float("inf")
            total += launch + max(road, flight) + recovery
    return total


def removal_saving(instance: Instance, subroute: Subroute, j: int) -> float:
    """Algorithm 2, including the conservative waiting-limited saving."""
    p = subroute.truck.index(j)
    i, k = subroute.truck[p-1], subroute.truck[p+1]
    saving = float(instance.truck_s[i, j]+instance.truck_s[j, k]-instance.truck_s[i, k])
    if subroute.drone is not None:
        shorter = [node for node in subroute.truck if node != j]
        flight = instance.flight(shorter[0], subroute.drone, shorter[-1])
        saving = min(saving, truck_time(instance, shorter)-flight)
    return saving


def remove_customer(subroutes: list[Subroute], j: int) -> list[Subroute]:
    return [Subroute([x for x in sub.truck if x != j], sub.drone) for sub in subroutes]


def apply_drone(subroutes, target, i, j, k):
    """Algorithm 5: split a free subroute and attach the new sortie."""
    changed = remove_customer(subroutes, j)
    route = changed[target].truck
    left, right = route.index(i), len(route)-1 if k == 0 else route.index(k)
    pieces = []
    if left:
        pieces.append(Subroute(route[:left+1]))
    pieces.append(Subroute(route[left:right+1], j))
    if right < len(route)-1:
        pieces.append(Subroute(route[right:]))
    return changed[:target]+pieces+changed[target+1:]


def solve_article(instance: Instance, initial: Solution, launch: float, recovery: float,
                  endurance: float, max_iterations: int = 1000) -> Solution:
    """Best positive reassignment until no improving eligible customer move remains."""
    started = perf_counter()
    subroutes = [Subroute(list(initial.moves[0].truck))]
    eligible = {c["id"] for c in instance.customers if c["drone_eligible"]}
    total = evaluate(instance, subroutes, launch, recovery, endurance)
    history = []
    status = "heuristic"
    for iteration in range(max_iterations):
        best_score, best = EPS, None
        for j in sorted(eligible):
            source = next(sub for sub in subroutes if j in sub.truck[1:-1])
            saving = removal_saving(instance, source, j)
            if saving <= EPS:
                continue
            reduced = remove_customer(subroutes, j)
            for index, subroute in enumerate(subroutes):
                route = reduced[index].truck
                if subroute.drone is not None:
                    # Algorithm 3: truck insertion only in an occupied subroute.
                    for pos, (i, k) in enumerate(zip(route, route[1:])):
                        cost = float(instance.truck_s[i, j]+instance.truck_s[j, k]-instance.truck_s[i, k])
                        score = saving-cost
                        original_duration = max(truck_time(instance, subroute.truck),
                                                instance.flight(subroute.truck[0], subroute.drone, subroute.truck[-1]))+recovery
                        if score <= best_score or original_duration+cost > endurance+EPS:
                            continue
                        candidate = [Subroute(list(s.truck), s.drone) for s in reduced]
                        candidate[index].truck.insert(pos+1, j)
                        value = evaluate(instance, candidate, launch, recovery, endurance)
                        if value < total-EPS:
                            best_score, best = score, (candidate, value, "truck", i, j, k)
                else:
                    # Algorithm 4: every ordered pair in a free subroute.
                    for left in range(len(route)-1):
                        for right in range(left+1, len(route)):
                            i, k = route[left], route[right]
                            flight = instance.flight(i, j, k)
                            road = truck_time(instance, route[left:right+1])
                            if flight > endurance+EPS:
                                continue
                            cost = launch+max(road, flight)+recovery-road
                            score = saving-cost
                            if score <= best_score:
                                continue
                            candidate = apply_drone(subroutes, index, i, j, k)
                            value = evaluate(instance, candidate, launch, recovery, endurance)
                            if value < total-EPS:
                                best_score, best = score, (candidate, value, "drone", i, j, k)
        if best is None:
            break
        subroutes, total, vehicle, i, j, k = best
        if vehicle == "drone":
            eligible.difference_update({i, j, k})
        history.append({"iteration": iteration+1, "vehicle": vehicle, "i": i, "j": j, "k": k,
                        "score_s": best_score, "completion_s": total})
    else:
        status = "iteration_limit"
    moves = [Move(s.truck, s.drone, launch if s.drone else 0., recovery if s.drone else 0.) for s in subroutes]
    return Solution("article", status, total, moves, perf_counter()-started,
                    {"method": "Murray-Chu route-and-reassign, feasibility-checked adaptation",
                     "source": "2015 paper section 3.3 Algorithms 1-5, PDF pages 9-12",
                     "initial_tsp": "exact Held-Karp", "launch_s": launch, "recovery_s": recovery,
                     "endurance_convention": "flight plus waiting plus recovery; launch excluded",
                     "changes": history, "optimality_gap": None})
