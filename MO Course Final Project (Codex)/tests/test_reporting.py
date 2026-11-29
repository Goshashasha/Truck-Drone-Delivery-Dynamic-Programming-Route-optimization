"""Reporting regression checks: sample selection and repeatable paired time savings."""
import tempfile
import unittest
from pathlib import Path

from delivery.config import load_config
from delivery.plots import SCENARIOS, prune_route_maps, refresh_percentages, should_draw_route


class ReportingTests(unittest.TestCase):
    def test_full_batch_selects_twenty_maps_without_changing_sample_count(self):
        cfg = load_config()
        self.assertEqual(cfg["experiment"]["n_runs"], 50)
        selected = [i for i in range(50) if should_draw_route(cfg, i)]
        self.assertEqual(selected, list(range(5)))
        self.assertEqual(len(selected)*len(SCENARIOS), 20)

    def test_percentages_mean_time_saved_and_are_idempotent(self):
        rows = [{"instance_id": 0, "scenario": s, "completion_s": t} for s, t in
                [("truck_only", 100), ("simple_dp", 80), ("simple_dp_fast", 60), ("article", 110)]]
        refresh_percentages(rows)
        self.assertEqual([r["percentage_change"] for r in rows], [0, 20, 40, -10])
        refresh_percentages(rows)
        self.assertEqual([r["percentage_change"] for r in rows], [0, 20, 40, -10])

    def test_pruning_keeps_first_five_and_all_solutions(self):
        cfg = load_config()
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            (output/"solutions").mkdir()
            saved = output/"solutions"/"005_truck_only.json"
            saved.write_text("preserve")
            for i in range(1, 7):
                folder = output/"routes"/f"instance_{i:03d}"
                folder.mkdir(parents=True)
                for scenario in SCENARIOS:
                    (folder/f"{scenario}.png").write_text("generated")
            prune_route_maps(output, cfg)
            self.assertEqual(len(list((output/"routes").rglob("*.png"))), 20)
            self.assertTrue(saved.exists())
            self.assertFalse((output/"routes"/"instance_006").exists())


if __name__ == "__main__":
    unittest.main()
