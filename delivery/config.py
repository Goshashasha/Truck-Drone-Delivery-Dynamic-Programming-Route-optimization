"""Configuration loading, validation and provenance."""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path

DEFAULT = {
    "map": {"center_lat": 60.1699, "center_lon": 24.9384, "size_m": 2000,
            "road_buffer_m": 750, "max_access_distance_m": 150, "cache_dir": "cache",
            "overpass_urls": ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"],
            "request_timeout_s": 90, "connect_timeout_s": 15, "query_timeout_s": 60,
            "http_method": "GET", "user_agent": "TruckDroneResearch/0.1 (academic local experiment)",
            "osm_file": None, "osm_api_url": "https://api.openstreetmap.org/api/0.6/map"},
    "experiment": {"n_runs": 50, "n_customers": 12, "seed": 42,
                   "output_dir": "results/osm", "route_maps": "first", "route_map_limit": 5},
    "vehicles": {"truck_speed_kmh": 30, "drone_speed_kmh": 50, "endurance_s": 1800},
    "handling": {"launch_s": 60, "recovery_s": 60, "fast_launch_s": 1, "fast_recovery_s": 1},
    "article": {"max_iterations": 1000}, "depot": None,
    "plots": {"routes_dir": "routes", "format": "png", "dpi": 140,
              "figure_width": 9, "figure_height": 9, "truck_color": "blue",
              "truck_style": "-", "truck_width": 2.0, "drone_color": "green",
              "drone_style": "--", "drone_width": 1.8, "depot_color": "yellow",
              "depot_marker": "*", "depot_size": 420, "customer_color": "red",
              "customer_marker": "s", "customer_size": 36, "road_color": "#b9bfc5",
              "road_width": 0.6, "building_color": "#e3e5e7", "access_color": "#999999",
              "show_customer_labels": True, "show_access_connectors": True},
}


def load_config(path: str | Path | None = None) -> dict:
    """Merge JSON configuration with defaults and reject unsupported keys."""
    cfg = copy.deepcopy(DEFAULT)
    if path:
        raw = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        for key, value in raw.items():
            if key not in cfg:
                raise ValueError(f"Unknown configuration key: {key}")
            if isinstance(cfg[key], dict):
                if not isinstance(value, dict) or set(value) - set(cfg[key]):
                    raise ValueError(f"Invalid configuration section: {key}")
                cfg[key].update(value)
            else:
                cfg[key] = value
    validate_config(cfg)
    return cfg


def validate_config(cfg: dict) -> None:
    """Validate physical units, sizes and paired sensitivity settings."""
    for section, keys in {
        "map": ["size_m", "max_access_distance_m", "request_timeout_s", "connect_timeout_s", "query_timeout_s"],
        "vehicles": ["truck_speed_kmh", "drone_speed_kmh", "endurance_s"],
    }.items():
        for key in keys:
            x = cfg[section][key]
            if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x <= 0:
                raise ValueError(f"{section}.{key} must be positive and finite")
    for key in cfg["handling"]:
        x = cfg["handling"][key]
        if isinstance(x, bool) or not isinstance(x, (float, int)) or not math.isfinite(x) or x < 0:
            raise ValueError(f"handling.{key} must be nonnegative and finite")
    if cfg["handling"]["fast_launch_s"] > cfg["handling"]["launch_s"] or cfg["handling"]["fast_recovery_s"] > cfg["handling"]["recovery_s"]:
        raise ValueError("Fast handling must not exceed normal handling")
    for key in ["n_runs", "n_customers", "seed"]:
        x = cfg["experiment"][key]
        if type(x) is not int or x < (0 if key == "seed" else 1):
            raise ValueError(f"experiment.{key} must be an integer in range")
    if cfg["experiment"]["n_customers"] > 15:
        raise ValueError("Exact subset DP supports at most 15 customers; use 12 for the main experiment")
    if not -85 <= cfg["map"]["center_lat"] <= 85 or not -180 <= cfg["map"]["center_lon"] <= 180:
        raise ValueError("Invalid map centre")
    if cfg["map"]["road_buffer_m"] < 0 or cfg["map"]["size_m"] > 20000:
        raise ValueError("Require nonnegative buffer and local study area <=20 km")
    if cfg["map"]["http_method"] not in {"GET", "POST"}:
        raise ValueError("map.http_method must be GET or POST")
    if not cfg["map"]["overpass_urls"] or not all(url.startswith("https://") for url in cfg["map"]["overpass_urls"]):
        raise ValueError("map.overpass_urls must contain public HTTPS endpoints")
    if cfg["experiment"]["route_maps"] not in {"none", "first", "all"}:
        raise ValueError("route_maps must be none, first or all")
    if type(cfg["experiment"]["route_map_limit"]) is not int or cfg["experiment"]["route_map_limit"] < 0:
        raise ValueError("route_map_limit must be a nonnegative integer")
    if cfg["plots"]["format"] not in {"png", "svg", "pdf"}:
        raise ValueError("plots.format must be png, svg or pdf")
    for key in ["dpi", "figure_width", "figure_height", "truck_width", "drone_width", "depot_size", "customer_size", "road_width"]:
        if cfg["plots"][key] <= 0:
            raise ValueError(f"plots.{key} must be positive")
    if type(cfg["article"]["max_iterations"]) is not int or cfg["article"]["max_iterations"] < 1:
        raise ValueError("article.max_iterations must be a positive integer")
    if cfg["depot"] is not None:
        if not isinstance(cfg["depot"], list) or len(cfg["depot"]) != 2:
            raise ValueError("depot must be null or [latitude, longitude]")
        lat, lon = cfg["depot"]
        if not -85 <= lat <= 85 or not -180 <= lon <= 180:
            raise ValueError("Invalid depot coordinates")
        if not math.isclose(lat, cfg["map"]["center_lat"], abs_tol=1e-10) or not math.isclose(lon, cfg["map"]["center_lon"], abs_tol=1e-10):
            raise ValueError("Depot must coincide with map centre; change map.center_lat/center_lon together instead")
