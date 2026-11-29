"""Independent small-instance enumeration and model boundary cases."""
from __future__ import annotations

from functools import lru_cache
from itertools import permutations, combinations
import unittest
import numpy as np

from delivery.models import Instance
from delivery.solvers.simple_dp import RouteTable, StudentDP
from delivery.solvers.article import solve_article, Subroute, removal_saving
from delivery.validation import replay


def make_instance(truck, drone):
    truck, drone = np.asarray(truck, dtype=float), np.asarray(drone, dtype=float)
    n = len(truck)-1
    return Instance(0, 42, [{"id": j, "drone_eligible": True} for j in range(1, n+1)],
                    [[0., 0.]]*(n+1), [[0., 0.]]*(n+1), list(range(n+1)), truck, drone,
                    drone.T.copy(), {})


def brute_student(instance, launch, recovery, endurance):
    """Literal student recurrence with route orders enumerated, no route tables."""
    @lru_cache(None)
    def path(i, middle, k):
        best = float("inf")
        for order in permutations(middle):
            nodes = (i,)+order+(k,)
            best = min(best, sum(instance.truck_s[a, b] for a, b in zip(nodes, nodes[1:])))
        return best

    @lru_cache(None)
    def f(i, remaining):
        if not remaining:
            return instance.truck_s[i, 0]
        r = set(remaining)
        best = min(instance.truck_s[i, k]+f(k, tuple(sorted(r-{k}))) for k in remaining)
        for j in remaining:
            for k in remaining:
                if j == k:
                    continue
                options = sorted(r-{j, k})
                for size in range(len(options)+1):
                    for middle in combinations(options, size):
                        h = max(path(i, middle, k), instance.flight(i, j, k))
                        cost = launch+h+recovery
                        if h <= endurance+1e-9 and cost < path(i, tuple(sorted((*middle, j))), k)-1e-9:
                            next_r = tuple(sorted(r-{j, k}-set(middle)))
                            best = min(best, cost+f(k, next_r))
        return best
    return f(0, tuple(range(1, instance.n+1)))


class SolverTests(unittest.TestCase):
    def test_tsp_matches_permutation_enumeration(self):
        rng = np.random.default_rng(2)
        xy = rng.normal(size=(7, 2))
        times = np.linalg.norm(xy[:, None]-xy[None, :], axis=2)*100
        table = RouteTable(times)
        solution = table.truck_solution()
        expected = min(sum(times[a, b] for a, b in zip((0,)+p, p+(0,))) for p in permutations(range(1, 7)))
        self.assertAlmostEqual(solution.completion_s, expected)
        replay(make_instance(times, times/2), solution, 10000)

    def test_factored_dp_matches_literal_recurrence(self):
        for seed in range(4):
            rng = np.random.default_rng(seed)
            xy = rng.uniform(0, 100, (6, 2))
            # Road-like Manhattan matrix here is a *test*, not the real map metric.
            truck = np.sum(abs(xy[:, None]-xy[None, :]), axis=2)
            drone = np.linalg.norm(xy[:, None]-xy[None, :], axis=2)/2
            instance = make_instance(truck, drone)
            solver = StudentDP(instance, RouteTable(truck), 170.)
            values = []
            for overhead in [0., 1., 10., 60.]:
                solution = solver.solve("simple_dp", overhead, overhead)
                expected = brute_student(instance, overhead, overhead, 170.)
                self.assertAlmostEqual(solution.completion_s, expected, places=7)
                replay(instance, solution, 170.)
                values.append(solution.completion_s)
            self.assertEqual(values, sorted(values))

    def test_single_customer_article_depot_recovery(self):
        instance = make_instance([[0, 100], [100, 0]], [[0, 10], [10, 0]])
        table = RouteTable(instance.truck_s)
        baseline = table.truck_solution()
        student = StudentDP(instance, table, 1000).solve("simple_dp", 1, 1)
        article = solve_article(instance, baseline, 1, 1, 1000)
        self.assertEqual(student.completion_s, 200)
        self.assertEqual(article.completion_s, 22)
        self.assertEqual(article.moves[0].truck, [0, 0])
        replay(instance, article, 1000)

    def test_no_endurance_forces_truck(self):
        instance = make_instance([[0, 100, 100], [100, 0, 100], [100, 100, 0]],
                                 [[0, 10, 10], [10, 0, 10], [10, 10, 0]])
        table = RouteTable(instance.truck_s)
        dp = StudentDP(instance, table, .1).solve("simple_dp", 0, 0)
        self.assertEqual(dp.completion_s, table.truck_solution().completion_s)

    def test_waiting_counts_against_endurance(self):
        instance = make_instance([[0, 20, 100], [20, 0, 80], [100, 80, 0]],
                                 [[0, 2, 2], [2, 0, 2], [2, 2, 0]])
        table = RouteTable(instance.truck_s)
        tight = StudentDP(instance, table, 10).solve("simple_dp", 0, 0)
        loose = StudentDP(instance, table, 1000).solve("simple_dp", 0, 0)
        self.assertGreater(tight.completion_s, loose.completion_s)

    def test_article_eligibility_is_respected(self):
        instance = make_instance([[0, 100], [100, 0]], [[0, 10], [10, 0]])
        instance.customers[0]["drone_eligible"] = False
        initial = RouteTable(instance.truck_s).truck_solution()
        result = solve_article(instance, initial, 1, 1, 1000)
        self.assertEqual(result.completion_s, initial.completion_s)
        replay(instance, result, 1000)

    def test_article_waiting_limited_saving(self):
        instance = make_instance([[0, 30, 50, 40], [30, 0, 30, 40], [50, 30, 0, 40], [40, 40, 40, 0]],
                                 [[0, 10, 10, 40], [10, 0, 10, 40], [10, 10, 0, 40], [40, 40, 40, 0]])
        # Road after removing node 1 takes 50 s, existing drone flight takes 80 s.
        self.assertEqual(removal_saving(instance, Subroute([0, 1, 2], 3), 1), -30.)

    def test_article_multiple_sorties_replay_and_improvement(self):
        total_sorties = 0
        for seed in range(12):
            xy = np.random.default_rng(seed).uniform(0, 600, (9, 2))
            truck = np.sum(abs(xy[:, None]-xy[None, :]), axis=2)
            drone = np.linalg.norm(xy[:, None]-xy[None, :], axis=2)/2
            instance = make_instance(truck, drone)
            baseline = RouteTable(truck).truck_solution()
            solution = solve_article(instance, baseline, 5., 5., 1200.)
            replay(instance, solution, 1200.)
            self.assertLessEqual(solution.completion_s, baseline.completion_s)
            changes = [baseline.completion_s] + [x["completion_s"] for x in solution.metadata["changes"]]
            self.assertTrue(all(a > b for a, b in zip(changes, changes[1:])))
            total_sorties += sum(m.drone_customer is not None for m in solution.moves)
        self.assertGreater(total_sorties, 12)


if __name__ == "__main__":
    unittest.main()
