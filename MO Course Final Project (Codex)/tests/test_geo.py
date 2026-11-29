"""Geometry, actual road paths, building holes and reproducible sampling."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest
import networkx as nx
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from delivery.config import load_config, validate_config
from delivery.geo import attach_access, generate_instances, sample_inside, synthetic_city, load_city, download_osm, parse_osm_xml
from delivery.models import Instance
from delivery.validation import validate_instance


class GeographyTests(unittest.TestCase):
    def test_multiple_access_points_split_same_edge(self):
        graph = nx.Graph()
        graph.add_node(1, xy=[0., 0.])
        graph.add_node(2, xy=[100., 0.])
        graph.add_edge(1, 2, length=100., oneway_original="yes")
        graph, nodes, xy = attach_access(graph, [[20, 10], [80, 20], [20, -10]])
        self.assertEqual(nodes[0], nodes[2])
        self.assertEqual(nx.shortest_path_length(graph, nodes[1], nodes[0], weight="length"), 60)
        for u, v in graph.edges:
            self.assertAlmostEqual(LineString([graph.nodes[u]["xy"], graph.nodes[v]["xy"]]).length, graph[u][v]["length"])

    def test_sampling_avoids_holes(self):
        poly = Polygon([(0, 0), (10, 0), (10, 10), (0, 10)], holes=[[(2, 2), (8, 2), (8, 8), (2, 8)]])
        rng = np.random.default_rng(1)
        for _ in range(100):
            self.assertTrue(poly.contains(Point(sample_inside(poly, rng))))

    def test_instances_reproducible_and_in_buildings(self):
        cfg = load_config()
        cfg["experiment"]["n_runs"] = 2
        city = synthetic_city()
        a, b = generate_instances(city, cfg), generate_instances(city, cfg)
        buildings = {x["osm_id"]: x["polygon"] for x in city.buildings}
        self.assertNotEqual(a[0].seed, a[1].seed)
        for first, second in zip(a, b):
            validate_instance(city, first, cfg)
            self.assertEqual(first.customer_xy, second.customer_xy)
            self.assertEqual(len(set(c["building_id"] for c in first.customers)), 12)
            self.assertEqual(first.customer_xy[0], [0., 0.])
            for c in first.customers:
                self.assertTrue(buildings[c["building_id"]].contains(Point(c["xy"])))
            np.testing.assert_allclose(first.truck_s, first.truck_s.T)
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder)/"instance.json"
                first.save(path)
                reloaded = Instance.load(path)
                np.testing.assert_array_equal(first.truck_s, reloaded.truck_s)
                self.assertEqual(reloaded.seed, first.seed)

    def test_osm_oneway_road_retains_reverse_connectivity(self):
        cfg = load_config()
        lat, lon = cfg["map"]["center_lat"], cfg["map"]["center_lon"]
        elements = [{"type": "node", "id": 1, "lat": lat, "lon": lon},
                    {"type": "node", "id": 2, "lat": lat, "lon": lon+.001},
                    {"type": "way", "id": 9, "nodes": [1, 2], "tags": {"highway": "residential", "oneway": "yes"}}]
        with tempfile.TemporaryDirectory() as folder:
            snapshot = Path(folder)/"osm.json"
            snapshot.write_text(json.dumps({"raw": {"elements": elements}, "provenance": {}}))
            city = load_city(cfg, snapshot)
            self.assertTrue(nx.has_path(city.graph, 2, 1))
            self.assertGreater(city.graph[1][2]["length"], 0)
            self.assertEqual(city.graph[1][2]["oneway_original"], "yes")

    def test_invalid_config_rejected(self):
        cfg = load_config()
        cfg["handling"]["fast_launch_s"] = 61
        with self.assertRaises(ValueError):
            validate_config(cfg)

    def test_local_osm_xml_import_without_network(self):
        xml = '<osm version="0.6"><node id="1" lat="60.1699" lon="24.9384"/>' \
              '<node id="2" lat="60.1699" lon="24.9394"/>' \
              '<way id="8"><nd ref="1"/><nd ref="2"/><tag k="highway" v="residential"/>' \
              '<tag k="oneway" v="yes"/></way></osm>'
        cfg = load_config()
        self.assertEqual(len(parse_osm_xml(xml)["elements"]), 3)
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/"source.osm"
            source.write_text(xml, encoding="utf-8")
            cfg["map"]["osm_file"] = str(source)
            cfg["map"]["cache_dir"] = str(Path(folder)/"cache")
            city = load_city(cfg, download_osm(cfg))
            self.assertTrue(city.graph.has_edge(2, 1))
            self.assertEqual(city.metadata["source"], "local OpenStreetMap export")


if __name__ == "__main__":
    unittest.main()
