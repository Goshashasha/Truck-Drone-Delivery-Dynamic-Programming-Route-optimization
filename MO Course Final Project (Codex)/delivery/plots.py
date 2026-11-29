"""Save the two paired box plots and all four road-accurate route maps."""
from __future__ import annotations

from pathlib import Path
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PathCollection
from matplotlib.path import Path as MplPath
from matplotlib.lines import Line2D
import numpy as np

SCENARIOS = ["truck_only", "simple_dp", "simple_dp_fast", "article"]
LABELS = {"truck_only": "Truck only", "simple_dp": "Student DP", "simple_dp_fast": "Student DP: fast handling", "article": "Article heuristic"}


def should_draw_route(cfg: dict, instance_id: int) -> bool:
    mode = cfg["experiment"]["route_maps"]
    return mode == "all" or (mode == "first" and instance_id < cfg["experiment"].get("route_map_limit", 5))


def refresh_percentages(rows: list[dict]) -> None:
    """Derive time saved from absolute values; safe to repeat on existing results."""
    baselines = {r["instance_id"]: r.get("completion_s") for r in rows if r["scenario"] == "truck_only"}
    for row in rows:
        baseline = baselines.get(row["instance_id"])
        value = row.get("completion_s")
        row["percentage_change"] = 100*(baseline-value)/baseline if baseline is not None and baseline > 0 and value is not None else None
        if baseline is not None and value is not None and math.isclose(baseline, value, rel_tol=1e-12, abs_tol=1e-9):
            row["percentage_change"] = 0.0 if baseline > 0 else None


def prune_route_maps(output: Path, cfg: dict) -> None:
    """Remove only known generated image files outside the selected instance range."""
    import re
    root = (output / cfg["plots"]["routes_dir"]).resolve()
    if not root.is_relative_to(output.resolve()):
        raise ValueError("plots.routes_dir must stay inside the experiment output directory")
    if not root.exists():
        return
    for folder in root.iterdir():
        match = re.fullmatch(r"instance_(\d+)", folder.name)
        if not folder.is_dir() or not match or folder.is_symlink():
            continue
        if should_draw_route(cfg, int(match.group(1))-1):
            continue
        for scenario in SCENARIOS:
            for extension in ["png", "svg", "pdf"]:
                image = folder / f"{scenario}.{extension}"
                if image.is_file() and not image.is_symlink():
                    image.unlink()
        if not any(folder.iterdir()):
            folder.rmdir()


def _background(city):
    """Prepare shared road arrays/building compound paths once for 200 maps."""
    if hasattr(city, "_plot_geometry"):
        return city._plot_geometry
    from shapely.geometry.polygon import orient
    roads = np.asarray([[city.graph.nodes[u]["xy"], city.graph.nodes[v]["xy"]] for u, v in city.graph.edges()])
    paths = []
    for building in city.buildings:
        geom = building["polygon"]
        polygons = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
        for polygon in polygons:
            polygon = orient(polygon, sign=1.)
            vertices, codes = [], []
            for ring in [polygon.exterior, *polygon.interiors]:
                xy = list(ring.coords)
                vertices.extend(xy)
                codes.extend([MplPath.MOVETO]+[MplPath.LINETO]*(len(xy)-2)+[MplPath.CLOSEPOLY])
            paths.append(MplPath(vertices, codes))
    city._plot_geometry = roads, paths
    return roads, paths


def _atomic_figure(fig, output: Path, cfg: dict, **kwargs):
    """A cancelled export never leaves a truncated final PNG/SVG/PDF."""
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix+".tmp")
    fig.savefig(temporary, format=cfg["plots"]["format"], dpi=cfg["plots"]["dpi"], **kwargs)
    temporary.replace(output)


def valid_image(path: Path) -> bool:
    if not path.exists() or not path.stat().st_size:
        return False
    if path.suffix.lower() == ".png":
        from PIL import Image
        try:
            with Image.open(path) as img:
                img.verify()
        except (OSError, SyntaxError):
            return False
    return True


def route_map(city, instance, solution, cfg, output: Path) -> None:
    """Draw truck paths on original road geometry, flights as straight segments."""
    p = cfg["plots"]
    fig, ax = plt.subplots(figsize=(p["figure_width"], p["figure_height"]))
    try:
        roads, building_paths = _background(city)
        ax.add_collection(LineCollection(roads, colors=p["road_color"], linewidths=p["road_width"], zorder=1))
        # Compound paths preserve courtyards; one collection replaces 1,500 artists.
        ax.add_collection(PathCollection(building_paths, facecolors=p["building_color"], edgecolors="none", zorder=0))
        lookup = {node: data["xy"] for node, data in city.graph.nodes(data=True)}
        lookup.update({int(node): xy for node, xy in instance.metadata["road_extra_nodes"].items()})
        for move in solution.moves:
            for i, j in zip(move.truck, move.truck[1:]):
                xy = np.asarray([lookup[node] for node in instance.road_paths[f"{i},{j}"]])
                ax.plot(xy[:, 0], xy[:, 1], color=p["truck_color"], linestyle=p["truck_style"],
                        linewidth=p["truck_width"], zorder=3)
            if move.drone_customer is not None:
                xy = np.asarray([instance.access_xy[move.truck[0]], instance.customer_xy[move.drone_customer],
                                 instance.access_xy[move.truck[-1]]])
                ax.plot(xy[:, 0], xy[:, 1], color=p["drone_color"], linestyle=p["drone_style"],
                        linewidth=p["drone_width"], zorder=4)
        if p["show_access_connectors"]:
            for customer, access in zip(instance.customer_xy, instance.access_xy):
                ax.plot([customer[0], access[0]], [customer[1], access[1]], color=p["access_color"],
                        linewidth=0.65, linestyle=":", zorder=2)
        customers = np.asarray(instance.customer_xy[1:])
        ax.scatter(customers[:, 0], customers[:, 1], marker=p["customer_marker"], color=p["customer_color"],
                   s=p["customer_size"], zorder=6)
        if p["show_customer_labels"]:
            for j, (x, y) in enumerate(customers, 1):
                ax.annotate(str(j), (x, y), xytext=(4, 4), textcoords="offset points", fontsize=8, zorder=8)
        # The physical depot marker is exactly the configured centre, not its road projection.
        x, y = instance.customer_xy[0]
        ax.scatter([x], [y], marker=p["depot_marker"], color=p["depot_color"], edgecolors="black",
                   linewidths=0.9, s=p["depot_size"], zorder=9)
        legend = [Line2D([0], [0], color=p["truck_color"], linestyle=p["truck_style"], label="Truck route"),
                  Line2D([0], [0], color=p["drone_color"], linestyle=p["drone_style"], label="Drone sortie"),
                  Line2D([0], [0], marker=p["depot_marker"], color="none", markerfacecolor=p["depot_color"],
                         markeredgecolor="black", markersize=15, label="Depot (map centre)"),
                  Line2D([0], [0], marker=p["customer_marker"], color="none", markerfacecolor=p["customer_color"], label="Customers")]
        ax.legend(handles=legend, loc="upper right", fontsize=8)
        half = cfg["map"]["size_m"]/2
        ax.plot([-half, half, half, -half, -half], [-half, -half, half, half, -half],
                color="#777777", linewidth=.6, linestyle=":", zorder=1)
        ax.autoscale_view()
        ax.set_aspect("equal")
        ax.set_xlabel("East from map centre (m)")
        ax.set_ylabel("North from map centre (m)")
        handling = solution.metadata.get("launch_s", 0)
        recovery = solution.metadata.get("recovery_s", 0)
        prefix = "SYNTHETIC TEST — " if city.metadata["source_kind"] == "synthetic" else ""
        ax.set_title(f"{prefix}Instance {instance.id+1:03d} · {LABELS[solution.scenario]}\n"
                     f"Delivery: {solution.completion_s/60:.2f} min · launch/recovery: {handling:g}/{recovery:g} s")
        fig.text(.02, .01, city.metadata.get("attribution", "© OpenStreetMap contributors, ODbL"), fontsize=7)
        _atomic_figure(fig, output, cfg, bbox_inches="tight")
    finally:
        plt.close(fig)


def boxplots(rows: list[dict], output: Path, cfg: dict, source_kind: str) -> None:
    """Summarise only finite completed runs and display actual sample counts."""
    output.mkdir(parents=True, exist_ok=True)
    successful = [row for row in rows if row.get("completion_s") is not None]
    prefix = "Synthetic test: " if source_kind == "synthetic" else ""
    for name, scenarios, key, factor, ylabel in [
        ("delivery_time", SCENARIOS, "completion_s", 1/60, "Delivery completion time (minutes)"),
        ("percentage_change", SCENARIOS[1:], "percentage_change", 1., "Delivery time saved relative to paired truck-only (%)"),
    ]:
        fig, ax = plt.subplots(figsize=(10, 6))
        datasets, labels = [], []
        for scenario in scenarios:
            values = [float(r[key])*factor for r in successful if r["scenario"] == scenario and r.get(key) is not None]
            datasets.append(values)
            labels.append(f"{LABELS[scenario]}\n(n={len(values)})")
        # Matplotlib boxplot accepts empty groups and retains their n=0 labels.
        ax.boxplot(datasets, tick_labels=labels, showmeans=True)
        if key == "percentage_change":
            ax.axhline(0, color="grey", linewidth=1, linestyle="--")
        ax.set_ylabel(ylabel)
        ax.set_title(prefix + ("Absolute delivery time" if key == "completion_s" else "Delivery time reduction (positive = faster)"))
        ax.grid(axis="y", alpha=.25)
        fig.tight_layout()
        _atomic_figure(fig, output / f"{name}.{cfg['plots']['format']}", cfg)
        plt.close(fig)


def summary(rows: list[dict]) -> dict:
    result = {}
    for scenario in SCENARIOS:
        all_rows = [r for r in rows if r["scenario"] == scenario]
        vals = np.asarray([r["completion_s"] for r in all_rows if r.get("completion_s") is not None])
        result[scenario] = {"attempts": len(all_rows), "valid": len(vals),
                            "statuses": {status: sum(r["status"] == status for r in all_rows) for status in sorted({r["status"] for r in all_rows})}}
        if len(vals):
            result[scenario].update({"mean_min": float(np.mean(vals)/60), "median_min": float(np.median(vals)/60),
                                     "q1_min": float(np.quantile(vals, .25)/60), "q3_min": float(np.quantile(vals, .75)/60)})
    lookup = {(r["instance_id"], r["scenario"]): r.get("completion_s") for r in rows}
    differences = []
    for (idx, scenario), value in lookup.items():
        if scenario == "simple_dp" and value is not None and lookup.get((idx, "simple_dp_fast")) is not None:
            differences.append(value-lookup[idx, "simple_dp_fast"])
    result["sensitivity"] = {"paired_valid": len(differences), "positive_means": "fast handling saves time",
                             "mean_saving_s": float(np.mean(differences)) if differences else None,
                             "median_saving_s": float(np.median(differences)) if differences else None}
    return result
