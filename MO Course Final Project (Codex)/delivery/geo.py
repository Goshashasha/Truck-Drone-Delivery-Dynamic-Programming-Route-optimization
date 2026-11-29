"""OSM download/cache, metric road graph and reproducible building sampling.

No OSMnx dependency is needed: Overpass returns the actual OSM ways and nodes.
Every road segment is represented in both directions, including one-way ways.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import networkx as nx
import numpy as np
from pyproj import CRS, Transformer
import requests
from shapely import contains_xy
from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree

from .models import Instance


@dataclass
class CityMap:
    graph: nx.Graph
    buildings: list[dict]
    extent: tuple[float, float, float, float]
    metadata: dict


def projection(lat: float, lon: float):
    """Local azimuthal equidistant projection centred on the selected area."""
    crs = CRS.from_proj4(f"+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m +no_defs")
    return Transformer.from_crs(4326, crs, always_xy=True), Transformer.from_crs(crs, 4326, always_xy=True)


def parse_osm_xml(content: str) -> dict:
    """Convert an official OSM XML export to the shared Overpass-style structure."""
    root = ET.fromstring(content)
    elements = []
    for entry in root:
        kind = entry.tag
        if kind not in {"node", "way", "relation"}:
            continue
        obj = {"type": kind, "id": int(entry.attrib["id"])}
        if kind == "node":
            obj.update(lat=float(entry.attrib["lat"]), lon=float(entry.attrib["lon"]))
        elif kind == "way":
            obj["nodes"] = [int(node.attrib["ref"]) for node in entry.findall("nd")]
        else:
            obj["members"] = [{"type": m.attrib["type"], "ref": int(m.attrib["ref"]),
                               "role": m.attrib.get("role", "")} for m in entry.findall("member")]
        tags = {tag.attrib["k"]: tag.attrib["v"] for tag in entry.findall("tag")}
        if tags:
            obj["tags"] = tags
        elements.append(obj)
    if not elements:
        raise ValueError("OSM XML export is empty")
    return {"elements": elements}


def download_osm(cfg: dict, refresh: bool = False) -> Path:
    """Download a reproducibly keyed Overpass snapshot, or use its disk cache."""
    m = cfg["map"]
    lat, lon = m["center_lat"], m["center_lon"]
    _, inverse = projection(lat, lon)
    half = m["size_m"] / 2 + m["road_buffer_m"]
    corners = [inverse.transform(x, y) for x in [-half, half] for y in [-half, half]]
    west, east = min(p[0] for p in corners), max(p[0] for p in corners)
    south, north = min(p[1] for p in corners), max(p[1] for p in corners)
    bbox = f"{south:.8f},{west:.8f},{north:.8f},{east:.8f}"
    # Explicit access exclusions remain; only one-way restrictions are ignored.
    query = (f'[out:json][timeout:{m["query_timeout_s"]}];('
             f'way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link)$"]'
             f'["area"!="yes"]["access"!~"^(no|private)$"]["motor_vehicle"!~"^(no|private)$"]'
             f'["motorcar"!~"^(no|private)$"]({bbox});'
             f'way["building"]["building"!="no"]({bbox});'
             f'relation["building"]["building"!="no"]["type"="multipolygon"]({bbox});'
             ');out body;>;out skel qt;')
    key = hashlib.sha256(query.encode()).hexdigest()[:16]
    cache = Path(m["cache_dir"])
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / f"osm_{key}.json"
    if m["osm_file"]:
        source = Path(m["osm_file"])
        content = source.read_text(encoding="utf-8-sig")
        raw = parse_osm_xml(content) if content.lstrip().startswith("<") else json.loads(content)
        payload = raw if "raw" in raw else {"raw": raw, "provenance": {"source": "local OpenStreetMap export",
                   "file": str(source), "original_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                   "attribution": "© OpenStreetMap contributors, ODbL"}}
        if not payload.get("raw", {}).get("elements"):
            raise ValueError("Local OSM file must be .osm XML or Overpass JSON with elements")
        imported = cache / f"import_{hashlib.sha256(source.read_bytes()).hexdigest()[:16]}.json"
        imported.write_text(json.dumps(payload), encoding="utf-8")
        return imported
    if target.exists() and not refresh:
        return target
    errors = []
    for url in m["overpass_urls"]:
        print(f"  OSM request: {url}", flush=True)
        try:
            kwargs = {"params" if m["http_method"] == "GET" else "data": {"data": query}}
            response = requests.request(m["http_method"], url, **kwargs,
                                        timeout=(m["connect_timeout_s"], m["request_timeout_s"]),
                                        headers={"User-Agent": m["user_agent"]})
            response.raise_for_status()
            raw = response.json()
            if raw.get("remark") or not raw.get("elements"):
                raise ValueError(f"Incomplete or empty Overpass response: {raw.get('remark')}")
            payload = {"raw": raw, "provenance": {"source": "OpenStreetMap / Overpass",
                       "endpoint": url, "query": query, "downloaded_utc": datetime.now(timezone.utc).isoformat(),
                       "query_sha256": hashlib.sha256(query.encode()).hexdigest(),
                       "attribution": "© OpenStreetMap contributors, ODbL"}}
            temporary = target.with_suffix(".download")
            temporary.write_text(json.dumps(payload), encoding="utf-8")
            temporary.replace(target)
            return target
        except (requests.RequestException, ValueError) as exc:
            errors.append(f"{url}: {exc}")
            print(f"  OSM endpoint failed: {exc}", flush=True)
    # The official map API is a fallback for small city extents; it may refuse large exports.
    if m["osm_api_url"]:
        try:
            print(f"  Trying official OSM map API: {m['osm_api_url']}", flush=True)
            response = requests.get(m["osm_api_url"], params={"bbox": f"{west},{south},{east},{north}"},
                                    timeout=(m["connect_timeout_s"], m["request_timeout_s"]),
                                    headers={"User-Agent": m["user_agent"]})
            response.raise_for_status()
            raw = parse_osm_xml(response.text)
            payload = {"raw": raw, "provenance": {"source": "OpenStreetMap official map API",
                       "endpoint": m["osm_api_url"], "bbox": [west, south, east, north],
                       "downloaded_utc": datetime.now(timezone.utc).isoformat(), "query_sha256": key,
                       "attribution": "© OpenStreetMap contributors, ODbL"}}
            temporary = target.with_suffix(".download")
            temporary.write_text(json.dumps(payload), encoding="utf-8")
            temporary.replace(target)
            return target
        except (requests.RequestException, ValueError, ET.ParseError) as exc:
            errors.append(f"{m['osm_api_url']}: {exc}")
    raise RuntimeError("OSM download failed. No synthetic replacement was used.\n" + "\n".join(errors))


def load_city(cfg: dict, snapshot: Path) -> CityMap:
    """Build a road graph and building polygons including multipolygon holes."""
    from shapely.ops import polygonize, unary_union
    payload = json.loads(snapshot.read_text(encoding="utf-8"))
    elements = payload["raw"]["elements"]
    forward, _ = projection(cfg["map"]["center_lat"], cfg["map"]["center_lon"])
    nodes = {e["id"]: forward.transform(e["lon"], e["lat"]) for e in elements if e["type"] == "node"}
    ways = {e["id"]: e for e in elements if e["type"] == "way"}
    graph = nx.Graph()
    road_types = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified",
                  "residential", "living_street", "service", "motorway_link", "trunk_link",
                  "primary_link", "secondary_link", "tertiary_link"}
    for way in ways.values():
        tags = way.get("tags", {})
        if tags.get("highway") not in road_types or tags.get("area") == "yes":
            continue
        if any(tags.get(k) in {"no", "private"} for k in ["access", "motor_vehicle", "motorcar"]):
            continue
        for u, v in zip(way["nodes"], way["nodes"][1:]):
            if u not in nodes or v not in nodes or u == v:
                continue
            length = float(np.linalg.norm(np.subtract(nodes[u], nodes[v])))
            if length <= 0:
                continue
            for node in [u, v]:
                graph.add_node(node, xy=list(nodes[node]))
            if not graph.has_edge(u, v) or length < graph[u][v]["length"]:
                graph.add_edge(u, v, length=length, osm_way=way["id"], oneway_original=tags.get("oneway", "no"))
    if not graph:
        raise ValueError("No drivable roads in OSM snapshot")
    half = cfg["map"]["size_m"] / 2
    area = box(-half, -half, half, half)
    buildings, relation_members = [], set()
    for relation in [e for e in elements if e["type"] == "relation" and "building" in e.get("tags", {})]:
        rings = {"outer": [], "inner": []}
        member_ids = []
        for member in relation.get("members", []):
            way = ways.get(member["ref"]) if member["type"] == "way" else None
            role = member.get("role") or "outer"
            if way and role in rings and all(n in nodes for n in way["nodes"]):
                rings[role].append(LineString([nodes[n] for n in way["nodes"]]))
                member_ids.append(way["id"])
        outer = list(polygonize(unary_union(rings["outer"])))
        inner = list(polygonize(unary_union(rings["inner"])))
        if outer:
            geom = unary_union(outer).difference(unary_union(inner))
            if geom.is_valid and area.covers(geom) and geom.area > 1:
                buildings.append({"osm_id": f"relation/{relation['id']}", "polygon": geom})
                relation_members.update(member_ids)
    for way in ways.values():
        if "building" not in way.get("tags", {}) or way["tags"]["building"] == "no" or way["id"] in relation_members:
            continue
        ids = way["nodes"]
        if len(ids) < 4 or ids[0] != ids[-1] or not all(n in nodes for n in ids):
            continue
        geom = Polygon([nodes[n] for n in ids])
        if geom.is_valid and geom.area > 1 and area.covers(geom):
            buildings.append({"osm_id": f"way/{way['id']}", "polygon": geom})
    depot_xy = [0., 0.] if cfg["depot"] is None else list(forward.transform(cfg["depot"][1], cfg["depot"][0]))
    # Select the component nearest the fixed depot (not a different one per run).
    edges = list(graph.edges())
    lines = [LineString([graph.nodes[u]["xy"], graph.nodes[v]["xy"]]) for u, v in edges]
    nearest = int(STRtree(lines).nearest(Point(depot_xy)))
    component = nx.node_connected_component(graph, edges[nearest][0])
    graph = graph.subgraph(component).copy()
    metadata = {**payload["provenance"], "snapshot": str(snapshot), "snapshot_sha256": hashlib.sha256(snapshot.read_bytes()).hexdigest(),
                "projection": forward.target_crs.to_string(), "depot_requested_xy": depot_xy,
                "road_component_nodes": len(graph), "road_component_edges": graph.number_of_edges(),
                "geometry": "all original road segments bidirectional; buildings wholly inside study square",
                "source_kind": "osm"}
    return CityMap(graph, buildings, (-half, -half, half, half), metadata)


def road_index(graph: nx.Graph):
    edges = list(graph.edges())
    lines = [LineString([graph.nodes[u]["xy"], graph.nodes[v]["xy"]]) for u, v in edges]
    return edges, lines, STRtree(lines)


def sample_inside(geom, rng: np.random.Generator) -> list[float]:
    """Uniform area sampling, preserving courtyards and polygon holes."""
    x0, y0, x1, y1 = geom.bounds
    for _ in range(1000):
        points = rng.uniform([x0, y0], [x1, y1], size=(128, 2))
        found = np.flatnonzero(contains_xy(geom, points[:, 0], points[:, 1]))
        if len(found):
            return points[found[0]].tolist()
    raise ValueError("Unable to sample within a very thin building polygon")


def generate_instances(city: CityMap, cfg: dict) -> list[Instance]:
    """Sample buildings once per instance and split actual road edges at access points."""
    edges, lines, tree = road_index(city.graph)
    maximum = cfg["map"]["max_access_distance_m"]
    # Entire footprint is within access-distance threshold: no seed-dependent rejection bias.
    usable = []
    for building in sorted(city.buildings, key=lambda b: b["osm_id"]):
        geom = building["polygon"]
        anchor = geom.representative_point()
        idx = int(tree.nearest(anchor))
        if anchor.distance(lines[idx]) + np.hypot(geom.bounds[2]-geom.bounds[0], geom.bounds[3]-geom.bounds[1]) <= maximum:
            usable.append(building)
    n = cfg["experiment"]["n_customers"]
    if len(usable) < n:
        raise ValueError(f"Only {len(usable)} reachable usable buildings; need {n}. Enlarge map or access-distance limit.")
    city.metadata["usable_buildings"] = len(usable)
    seeds = np.random.SeedSequence(cfg["experiment"]["seed"]).spawn(cfg["experiment"]["n_runs"])
    instances = []
    for number, seedseq in enumerate(seeds):
        seed = int(seedseq.generate_state(1, dtype=np.uint64)[0])
        rng = np.random.default_rng(seed)
        selected = [usable[int(i)] for i in rng.choice(len(usable), size=n, replace=False)]
        points = [city.metadata["depot_requested_xy"]] + [sample_inside(b["polygon"], rng) for b in selected]
        graph, access_nodes, access_xy = attach_access(city.graph, points, edges, lines, tree)
        customers = [{"id": j, "building_id": selected[j-1]["osm_id"], "xy": points[j],
                      "access_xy": access_xy[j], "access_distance_m": float(np.linalg.norm(np.subtract(points[j], access_xy[j]))),
                      "drone_eligible": True} for j in range(1, n+1)]
        truck = np.zeros((n+1, n+1))
        paths = {}
        for i, node in enumerate(access_nodes):
            distances, routes = nx.single_source_dijkstra(graph, node, weight="length")
            for j, dest in enumerate(access_nodes):
                truck[i, j] = distances[dest] / (cfg["vehicles"]["truck_speed_kmh"] / 3.6)
                paths[f"{i},{j}"] = routes[dest]
        access = np.asarray(access_xy)
        customer = np.asarray(points)
        speed = cfg["vehicles"]["drone_speed_kmh"] / 3.6
        drone_out = np.linalg.norm(access[:, None, :] - customer[None, :, :], axis=2) / speed
        drone_in = drone_out.T.copy()
        extra_nodes = {str(node): graph.nodes[node]["xy"] for node in access_nodes if node < 0}
        instances.append(Instance(number, seed, customers, access_xy, points, access_nodes,
                                  truck, drone_out, drone_in, paths,
                                  {"source_kind": city.metadata["source_kind"], "road_extra_nodes": extra_nodes,
                                   "access_convention": "handover at nearest road projection; zero off-road/service time",
                                   "eligibility": "all parcels assumed UAV eligible; no inferred mass/energy model"}))
    return instances


def attach_access(base, points, edges=None, lines=None, tree=None):
    """Split road edges at projections; multiple customers on one edge stay connected."""
    if edges is None:
        edges, lines, tree = road_index(base)
    graph = base.copy()
    groups, access_nodes, access_xy = {}, [], []
    next_id = -1
    for xy in points:
        index = int(tree.nearest(Point(xy)))
        line = lines[index]
        distance = line.project(Point(xy))
        p = line.interpolate(distance)
        u, v = edges[index]
        if distance < 1e-7:
            node = u
        elif line.length - distance < 1e-7:
            node = v
        else:
            same = next((item for item in groups.get(index, []) if abs(item[0]-distance) < 1e-7), None)
            if same:
                node = same[1]
            else:
                node, next_id = next_id, next_id-1
                graph.add_node(node, xy=[p.x, p.y])
                groups.setdefault(index, []).append((distance, node))
        access_nodes.append(node)
        access_xy.append(list(graph.nodes[node]["xy"]))
    for index, additions in groups.items():
        u, v = edges[index]
        attrs = dict(graph[u][v])
        graph.remove_edge(u, v)
        ordered = [(0., u)] + sorted(additions) + [(lines[index].length, v)]
        for (d1, a), (d2, b) in zip(ordered, ordered[1:]):
            graph.add_edge(a, b, **{**attrs, "length": d2-d1})
    return graph, access_nodes, access_xy


def synthetic_city() -> CityMap:
    """Clearly labelled, deterministic offline fixture; never substituted for OSM."""
    graph = nx.Graph()
    for x in range(7):
        for y in range(7):
            node = x*7+y+1
            graph.add_node(node, xy=[(x-3)*200., (y-3)*200.])
            for dx, dy in [(1, 0), (0, 1)]:
                if x+dx < 7 and y+dy < 7:
                    graph.add_edge(node, (x+dx)*7+y+dy+1, length=200., osm_way=0, oneway_original="yes")
    buildings = []
    for x in range(6):
        for y in range(6):
            cx, cy = (x-3)*200+80, (y-3)*200+80
            buildings.append({"osm_id": f"synthetic/{x}/{y}", "polygon": box(cx-12, cy-12, cx+12, cy+12)})
    return CityMap(graph, buildings, (-650., -650., 650., 650.),
                   {"source_kind": "synthetic", "source": "offline test fixture, NOT OpenStreetMap",
                    "depot_requested_xy": [0., 0.], "projection": "synthetic local metres",
                    "attribution": "Synthetic test data"})
