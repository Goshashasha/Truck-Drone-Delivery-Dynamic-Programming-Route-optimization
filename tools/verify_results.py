"""Offline audit: python -m tools.verify_results results/osm."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from delivery.experiment import load_solution, restore_city, write_json
from delivery.models import Instance
from delivery.plots import SCENARIOS, valid_image, should_draw_route
from delivery.validation import replay, validate_instance


def verify(output: Path, write_report: bool = True) -> dict:
    cfg = json.loads((output/"effective_config.json").read_text(encoding="utf-8"))
    city = restore_city(output/"map.json")
    rows = json.loads((output/"results.json").read_text(encoding="utf-8"))
    n = cfg["experiment"]["n_runs"]
    lookup = {(row["instance_id"], row["scenario"]): row for row in rows}
    if len(lookup) != n*4 or len(rows) != n*4:
        raise ValueError("Missing or repeated scenario results")
    maps, solutions = 0, 0
    for number in range(n):
        instance = Instance.load(output/"instances"/f"{number:03d}.json")
        if instance.n != cfg["experiment"]["n_customers"]:
            raise ValueError("Incorrect customer count")
        validate_instance(city, instance, cfg)
        baseline = lookup[number, "truck_only"]["completion_s"]
        for scenario in SCENARIOS:
            row = lookup[number, scenario]
            result = load_solution(output/"solutions"/f"{number:03d}_{scenario}.json")
            replay(instance, result, cfg["vehicles"]["endurance_s"])
            if result.scenario != scenario or not math.isclose(row["completion_s"], result.completion_s, abs_tol=1e-6):
                raise ValueError("Scenario table disagrees with saved solution")
            if baseline > 0:
                expected = 100*(baseline-result.completion_s)/baseline
                if not math.isclose(expected, row["percentage_change"], abs_tol=1e-7):
                    raise ValueError("Incorrect paired percentage")
            solutions += 1
            should_have_map = should_draw_route(cfg, number)
            if should_have_map:
                file = output/cfg["plots"]["routes_dir"]/f"instance_{number+1:03d}"/f"{scenario}.{cfg['plots']['format']}"
                if not valid_image(file):
                    raise ValueError(f"Missing or corrupt map: {file}")
                maps += 1
        normal = lookup[number, "simple_dp"]["completion_s"]
        fast = lookup[number, "simple_dp_fast"]["completion_s"]
        if not fast <= normal+1e-6 or not normal <= baseline+1e-6:
            raise ValueError("Student DP monotonicity violated")
    for name in ["delivery_time", "percentage_change"]:
        file = output/"plots"/f"{name}.{cfg['plots']['format']}"
        if not valid_image(file):
            raise ValueError(f"Missing or corrupt box plot: {file}")
    report = {"verified": True, "source_kind": city.metadata["source_kind"], "instances": n,
              "customers_per_instance": cfg["experiment"]["n_customers"],
              "solutions": solutions, "route_maps": maps, "box_plots": 2,
              "checks": ["building containment", "road-only path geometry", "travel-time matrices",
                         "exactly-once customer service", "model-specific endurance and timeline",
                         "paired percentages", "DP monotonicity", "map file integrity"]}
    if write_report:
        write_json(output/"validation.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", nargs="?", default="results/osm")
    parser.add_argument("--read-only", action="store_true", help="Check without writing validation.json")
    args = parser.parse_args()
    print(json.dumps(verify(Path(args.output), write_report=not args.read_only), indent=2))
