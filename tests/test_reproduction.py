"""Offline reruns preserve their inputs and actually recompute equivalent objectives."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from delivery.config import load_config
from delivery.experiment import run
from tools.rerun_saved import rerun


class ReproductionTests(unittest.TestCase):
    def test_rerun_protects_source_and_recomputes_objectives(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source"
            output = Path(folder) / "rerun"
            cfg = load_config()
            cfg["experiment"].update(output_dir=str(source), n_runs=1, n_customers=3, route_maps="none")
            run(cfg, synthetic=True)
            before = {p.relative_to(source): hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in source.rglob("*") if p.is_file()}
            for unsafe in [source, source / "nested", source.parent]:
                with self.assertRaises(ValueError):
                    rerun(source, unsafe)
            rerun(source, output)
            old = json.loads((source / "results.json").read_text())
            new = json.loads((output / "results.json").read_text())
            self.assertEqual([r["completion_s"] for r in old], [r["completion_s"] for r in new])
            self.assertTrue(json.loads((output / "run_status.json").read_text())["complete"])
            after = {p.relative_to(source): hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in source.rglob("*") if p.is_file()}
            self.assertEqual(before, after)
            with self.assertRaises(ValueError):
                rerun(source, output)
