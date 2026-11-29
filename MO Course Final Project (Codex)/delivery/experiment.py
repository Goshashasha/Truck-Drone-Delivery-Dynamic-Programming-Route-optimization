"""Prepare immutable instances, run four paired methods, checkpoint and export."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import csv
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
from time import perf_counter
import traceback

import networkx as nx
from shapely.geometry import mapping, shape

from .geo import CityMap, download_osm, generate_instances, load_city, synthetic_city
from .models import Instance, Move, Solution
from .plots import SCENARIOS, boxplots, route_map, summary, valid_image, should_draw_route, refresh_percentages, prune_route_maps
from .solvers.simple_dp import RouteTable, StudentDP, warmup
from .solvers.article import solve_article
from .validation import replay, validate_instance


def write_json(path: Path, obj) -> None:
    """Atomic JSON checkpoint with no nonstandard NaN/Infinity values."""
    temporary = path.with_suffix(path.suffix+".tmp")
    temporary.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    temporary.replace(path)


def save_city(city: CityMap, path: Path) -> None:
    write_json(path, {"nodes": [[node, attrs["xy"]] for node, attrs in city.graph.nodes(data=True)],
                      "edges": [[u, v, attrs] for u, v, attrs in city.graph.edges(data=True)],
                      "buildings": [{"osm_id": b["osm_id"], "geometry": mapping(b["polygon"])} for b in city.buildings],
                      "extent": city.extent, "metadata": city.metadata})


def restore_city(path: Path) -> CityMap:
    raw = json.loads(path.read_text(encoding="utf-8"))
    graph = nx.Graph()
    graph.add_nodes_from((node, {"xy": xy}) for node, xy in raw["nodes"])
    graph.add_edges_from((u, v, attrs) for u, v, attrs in raw["edges"])
    return CityMap(graph, [{"osm_id": b["osm_id"], "polygon": shape(b["geometry"])} for b in raw["buildings"]],
                   tuple(raw["extent"]), raw["metadata"])


def fingerprint(cfg: dict, synthetic: bool) -> str:
    return hashlib.sha256(json.dumps({"config": cfg, "synthetic": synthetic}, sort_keys=True).encode()).hexdigest()


def prepare(cfg: dict, synthetic: bool = False) -> tuple[CityMap, list[Instance], Path]:
    """Create or reopen an identical dataset; refuse to mix configurations."""
    output = Path(cfg["experiment"]["output_dir"])
    manifest = output / "manifest.json"
    expected = fingerprint(cfg, synthetic)
    if manifest.exists():
        saved = json.loads(manifest.read_text(encoding="utf-8"))
        if saved["fingerprint"] != expected:
            # A version may add optional configuration keys while a download is running.
            # Only accept missing keys filled with today's defaults, never changed values.
            from .config import load_config
            normalised_saved = load_config(output / "effective_config.json")
            same_source = (saved["source_kind"] == "synthetic") == synthetic
            # Rendering options can change without regenerating/solving the dataset.
            for key in ["route_maps", "route_map_limit"]:
                normalised_saved["experiment"][key] = cfg["experiment"][key]
            normalised_saved["plots"] = cfg["plots"]
            if normalised_saved != cfg or not same_source:
                raise ValueError(f"{output} already contains another configuration. Choose a new --output directory.")
            saved.setdefault("configuration_upgrades", []).append({"old_fingerprint": saved["fingerprint"],
                         "new_fingerprint": expected, "reason": "Updated rendering options or added default keys; solver inputs unchanged"})
            saved["fingerprint"] = expected
            write_json(output / "effective_config.json", cfg)
            write_json(manifest, saved)
        city = restore_city(output / "map.json")
        instances = [Instance.load(output / "instances" / f"{i:03d}.json") for i in range(cfg["experiment"]["n_runs"])]
        for instance in instances:
            validate_instance(city, instance, cfg)
        print(f"Reusing {len(instances)} saved instances from {output}", flush=True)
        return city, instances, output
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Nonempty output directory without completed dataset manifest: {output}. Choose another --output.")
    print("Preparing synthetic test map (NOT OSM)..." if synthetic else "Downloading/loading OpenStreetMap roads and buildings...", flush=True)
    city = synthetic_city() if synthetic else load_city(cfg, download_osm(cfg))
    instances = generate_instances(city, cfg)
    for instance in instances:
        validate_instance(city, instance, cfg)
    (output / "instances").mkdir(parents=True, exist_ok=True)
    (output / "solutions").mkdir(exist_ok=True)
    save_city(city, output / "map.json")
    write_json(output / "effective_config.json", cfg)
    for instance in instances:
        instance.save(output / "instances" / f"{instance.id:03d}.json")
    versions = {}
    for name in ["numpy", "networkx", "matplotlib", "requests", "shapely", "pyproj", "numba", "pypdf"]:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = "not installed"
    write_json(manifest, {"fingerprint": expected, "created_utc": datetime.now(timezone.utc).isoformat(),
                          "source_kind": city.metadata["source_kind"], "python": platform.python_version(),
                          "packages": versions, "instances": len(instances), "customers_per_instance": instances[0].n,
                          "planned_scenarios": len(instances)*4, "geography": city.metadata})
    print(f"Saved {len(instances)} instances x {instances[0].n} customers in {output}", flush=True)
    return city, instances, output


def export_rows(rows: list[dict], output: Path, cfg: dict, source_kind: str) -> None:
    refresh_percentages(rows)
    fields = ["instance_id", "seed", "scenario", "status", "completion_s", "percentage_change",
              "solver_runtime_s", "shared_preprocessing_s", "drone_customers", "error"]
    temporary = output / "results.csv.tmp"
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(output / "results.csv")
    write_json(output / "results.json", rows)
    write_json(output / "summary.json", summary(rows))


def load_solution(path: Path) -> Solution:
    obj = json.loads(path.read_text(encoding="utf-8"))
    obj["moves"] = [Move(**m) for m in obj["moves"]]
    return Solution(**obj)


def run(cfg: dict, synthetic: bool = False, resume: bool = False) -> Path:
    city, instances, output = prepare(cfg, synthetic)
    existing = list((output / "solutions").glob("*.json"))
    if existing and not resume:
        raise ValueError("Solutions already exist; use --resume to verify and reuse checkpoints, or choose a new --output.")
    prune_route_maps(output, cfg)
    print("Compiling exact DP kernels (first run only)...", flush=True)
    started = perf_counter()
    warmup()
    write_json(output / "jit_timing.json", {"warmup_s": perf_counter()-started, "excluded_from_solver_runtime": True})
    rows, plot_errors = [], []
    vehicles, h = cfg["vehicles"], cfg["handling"]
    for instance in instances:
        print(f"Instance {instance.id+1}/{len(instances)}", flush=True)
        cached = {}
        if resume:
            for scenario in SCENARIOS:
                path = output / "solutions" / f"{instance.id:03d}_{scenario}.json"
                if path.exists():
                    cached[scenario] = load_solution(path)
                    replay(instance, cached[scenario], vehicles["endurance_s"])
        table = student = None
        preprocessing = 0.
        table_error = None
        if len(cached) != 4:
            try:
                start = perf_counter()
                table = RouteTable(instance.truck_s)
                preprocessing = perf_counter()-start
            except Exception as exc:
                table_error = exc
        solutions = dict(cached)
        for scenario in SCENARIOS:
            error = ""
            runtime = 0.
            try:
                if scenario not in solutions:
                    if table_error:
                        raise table_error
                    if scenario == "truck_only":
                        result = table.truck_solution()
                    elif scenario.startswith("simple_dp"):
                        if student is None:
                            start = perf_counter()
                            student = StudentDP(instance, table, vehicles["endurance_s"])
                            preprocessing += perf_counter()-start
                        fast = scenario.endswith("fast")
                        result = student.solve(scenario, h["fast_launch_s"] if fast else h["launch_s"],
                                               h["fast_recovery_s"] if fast else h["recovery_s"])
                    else:
                        initial = solutions.get("truck_only") or table.truck_solution()
                        result = solve_article(instance, initial, h["launch_s"], h["recovery_s"],
                                               vehicles["endurance_s"], cfg["article"]["max_iterations"])
                    replay(instance, result, vehicles["endurance_s"])
                    result.metadata["shared_preprocessing_s"] = preprocessing
                    write_json(output / "solutions" / f"{instance.id:03d}_{scenario}.json", asdict(result))
                    solutions[scenario] = result
                result = solutions[scenario]
                runtime = result.runtime_s
                print(f"  {scenario}: {result.completion_s/60:.3f} min ({result.status}, {runtime:.3f} s)", flush=True)
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                with (output / "errors.log").open("a", encoding="utf-8") as stream:
                    stream.write(f"Instance {instance.id} / {scenario}\n{traceback.format_exc()}\n")
                print(f"  {scenario}: ERROR {error}", flush=True)
            result = solutions.get(scenario)
            baseline = solutions.get("truck_only")
            rows.append({"instance_id": instance.id, "seed": instance.seed, "scenario": scenario,
                         "status": result.status if result else "error", "completion_s": result.completion_s if result else None,
                         "percentage_change": 100*(baseline.completion_s-result.completion_s)/baseline.completion_s
                         if result and baseline and baseline.completion_s > 0 else None,
                         "solver_runtime_s": runtime, "shared_preprocessing_s": result.metadata.get("shared_preprocessing_s", preprocessing) if result else preprocessing,
                         "drone_customers": sum(m.drone_customer is not None for m in result.moves) if result else None,
                         "error": error})
            draw = should_draw_route(cfg, instance.id)
            if result and draw:
                try:
                    target = output / cfg["plots"]["routes_dir"] / f"instance_{instance.id+1:03d}" / f"{scenario}.{cfg['plots']['format']}"
                    if not resume or not valid_image(target):
                        route_map(city, instance, result, cfg, target)
                except Exception as exc:
                    plot_errors.append({"instance_id": instance.id, "scenario": scenario, "error": str(exc)})
                    print(f"  Map export failed: {exc}", flush=True)
        if all(s in solutions for s in ["truck_only", "simple_dp", "simple_dp_fast"]):
            base, normal, fast = [solutions[s].completion_s for s in SCENARIOS[:3]]
            if not fast <= normal+1e-6 or not normal <= base+1e-6:
                raise AssertionError("Paired DP monotonicity validation failed")
        export_rows(rows, output, cfg, city.metadata["source_kind"])
    boxplots(rows, output / "plots", cfg, city.metadata["source_kind"])
    write_json(output / "plot_errors.json", plot_errors)
    write_json(output / "run_status.json", {"attempted": len(rows), "valid": sum(r["completion_s"] is not None for r in rows),
                                           "map_errors": len(plot_errors), "complete": all(r["completion_s"] is not None for r in rows) and not plot_errors})
    print(f"Finished: {output / 'results.csv'}; box plots in {output / 'plots'}; route maps in {output / cfg['plots']['routes_dir']}", flush=True)
    return output


def replot(output: Path, style_config: str | None = None) -> None:
    cfg = json.loads((output / "effective_config.json").read_text(encoding="utf-8"))
    if style_config:
        from .config import load_config
        requested = load_config(style_config)
        cfg["plots"] = requested["plots"]
        for key in ["route_maps", "route_map_limit"]:
            cfg["experiment"][key] = requested["experiment"][key]
    else:
        cfg["experiment"].setdefault("route_map_limit", 5)
    city = restore_city(output / "map.json")
    rows = json.loads((output / "results.json").read_text(encoding="utf-8"))
    export_rows(rows, output, cfg, city.metadata["source_kind"])
    prune_route_maps(output, cfg)
    boxplots(rows, output / "plots", cfg, city.metadata["source_kind"])
    for instance_file in sorted((output / "instances").glob("*.json")):
        if not should_draw_route(cfg, int(instance_file.stem)):
            continue
        instance = Instance.load(instance_file)
        for scenario in SCENARIOS:
            path = output / "solutions" / f"{instance.id:03d}_{scenario}.json"
            if path.exists():
                solution = load_solution(path)
                replay(instance, solution, cfg["vehicles"]["endurance_s"])
                route_map(city, instance, solution, cfg, output / cfg["plots"]["routes_dir"] /
                          f"instance_{instance.id+1:03d}" / f"{scenario}.{cfg['plots']['format']}")
    write_json(output / "effective_config.json", cfg)
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    manifest["fingerprint"] = fingerprint(cfg, city.metadata["source_kind"] == "synthetic")
    manifest["percentage_convention"] = "100 * (truck_only - scenario) / truck_only; positive means time saved"
    write_json(output / "manifest.json", manifest)
