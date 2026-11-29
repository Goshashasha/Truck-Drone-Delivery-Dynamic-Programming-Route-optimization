"""Exact subset DP implementing equations (3)–(13) of the student's model.

For each served segment/end point we minimise over the drone customer first.
This factors the original recursion without pruning any admissible move.
The two handling settings share the expensive road-route/segment tables.
"""
from __future__ import annotations

from time import perf_counter
import numpy as np
from numba import njit

from ..models import Instance, Move, Solution


@njit(cache=True)
def _paths(times):
    n = len(times) - 1
    size = 1 << n
    paths = np.full((n + 1, size, n + 1), np.inf)
    for start in range(n + 1):
        paths[start, 0, start] = 0.0
        for mask in range(1, size):
            if start > 0 and mask & (1 << (start - 1)):
                continue
            for k in range(1, n + 1):
                kb = 1 << (k - 1)
                if not mask & kb:
                    continue
                rest = mask ^ kb
                if rest == 0:
                    paths[start, mask, k] = times[start, k]
                else:
                    best = np.inf
                    for prev in range(1, n + 1):
                        if rest & (1 << (prev - 1)):
                            best = min(best, paths[start, rest, prev] + times[prev, k])
                    paths[start, mask, k] = best
    return paths


@njit(cache=True)
def _segments(paths, drone_out, drone_in, endurance):
    n = len(drone_out) - 1
    size = 1 << n
    costs = np.full_like(paths, np.inf)
    drone = np.full(paths.shape, -1, dtype=np.int16)
    for i in range(n + 1):
        for mask in range(1, size):
            if i and mask & (1 << (i - 1)):
                continue
            for k in range(1, n + 1):
                kb = 1 << (k - 1)
                if not mask & kb:
                    continue
                for j in range(1, n + 1):
                    jb = 1 << (j - 1)
                    if j == k or not mask & jb:
                        continue
                    flight = drone_out[i, j] + drone_in[j, k]
                    h = max(paths[i, mask ^ jb, k], flight)
                    if h <= endurance + 1e-9 and h < costs[i, mask, k]:
                        costs[i, mask, k] = h
                        drone[i, mask, k] = j
    return costs, drone


@njit(cache=True)
def _solve(times, paths, segments, overhead):
    n = len(times) - 1
    size = 1 << n
    f = np.full((size, n + 1), np.inf)
    chosen_mask = np.zeros((size, n + 1), dtype=np.int32)
    chosen_end = np.zeros((size, n + 1), dtype=np.int16)
    is_drone = np.zeros((size, n + 1), dtype=np.bool_)
    for i in range(n + 1):
        f[0, i] = times[i, 0]
    for remaining in range(1, size):
        for i in range(n + 1):
            if i and remaining & (1 << (i - 1)):
                continue
            best = np.inf
            bm, bk, bd = 0, 0, False
            for k in range(1, n + 1):
                bit = 1 << (k - 1)
                if remaining & bit:
                    value = times[i, k] + f[remaining ^ bit, k]
                    if value < best:
                        best, bm, bk, bd = value, bit, k, False
            mask = remaining
            while mask:
                # At least two customers: one drone, one truck rendezvous.
                if mask & (mask - 1):
                    for k in range(1, n + 1):
                        if mask & (1 << (k - 1)):
                            cost = segments[i, mask, k] + overhead
                            # Equation (9), strict positive saving.
                            if cost < paths[i, mask, k] - 1e-9:
                                value = cost + f[remaining ^ mask, k]
                                if value < best:
                                    best, bm, bk, bd = value, mask, k, True
                mask = (mask - 1) & remaining
            f[remaining, i] = best
            chosen_mask[remaining, i] = bm
            chosen_end[remaining, i] = bk
            is_drone[remaining, i] = bd
    return f[-1, 0], chosen_mask, chosen_end, is_drone


class RouteTable:
    """Held–Karp route costs for every start, customer subset and last node."""

    def __init__(self, times: np.ndarray):
        self.times = np.ascontiguousarray(times, dtype=np.float64)
        self.paths = _paths(self.times)

    def route(self, start: int, mask: int, end: int) -> list[int]:
        reverse = [end]
        while mask:
            mask ^= 1 << (end - 1)
            if not mask:
                break
            end = min((j for j in range(1, len(self.times)) if mask & (1 << (j - 1))),
                      key=lambda j: self.paths[start, mask, j] + self.times[j, end])
            reverse.append(end)
        return [start] + reverse[::-1]

    def truck_solution(self) -> Solution:
        start = perf_counter()
        full = (1 << (len(self.times) - 1)) - 1
        last = min(range(1, len(self.times)), key=lambda k: self.paths[0, full, k] + self.times[k, 0])
        route = self.route(0, full, last) + [0]
        total = float(self.paths[0, full, last] + self.times[last, 0])
        return Solution("truck_only", "optimal", total, [Move(route)], perf_counter() - start,
                        {"method": "exact Held-Karp TSP"})


class StudentDP:
    """Reuse segment costs for the normal and fast handling scenarios."""

    def __init__(self, instance: Instance, table: RouteTable, endurance: float):
        self.instance = instance
        self.table = table
        self.segments, self.drone = _segments(table.paths, instance.drone_out_s,
                                             instance.drone_in_s, endurance)

    def solve(self, scenario: str, launch: float, recovery: float) -> Solution:
        start = perf_counter()
        value, masks, ends, airborne = _solve(self.table.times, self.table.paths,
                                             self.segments, launch + recovery)
        remaining, current = (1 << self.instance.n) - 1, 0
        moves = []
        while remaining:
            mask = int(masks[remaining, current])
            end = int(ends[remaining, current])
            if airborne[remaining, current]:
                j = int(self.drone[current, mask, end])
                route = self.table.route(current, mask ^ (1 << (j - 1)), end)
                moves.append(Move(route, j, launch, recovery))
            else:
                moves.append(Move([current, end]))
            remaining ^= mask
            current = end
        moves.append(Move([current, 0]))
        return Solution(scenario, "optimal", float(value), moves, perf_counter() - start,
                        {"method": "exact student subset DP", "launch_s": launch,
                         "recovery_s": recovery, "depot_drone_recovery": False,
                         "endurance_convention": "flight plus waiting, excludes handling"})


def warmup() -> None:
    """Compile on a tiny input so JIT time is reported separately from solving."""
    t = np.array([[0., 10., 10.], [10., 0., 10.], [10., 10., 0.]])
    p = _paths(t)
    seg, _ = _segments(p, t, t, 100.)
    _solve(t, p, seg, 2.)
