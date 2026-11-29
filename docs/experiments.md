# Experiment record and reproducibility

English is authoritative. [Русский](translations/ru/experiments.md) · [中文](translations/zh/experiments.md)

## Published batch

[experiment_03](../results/experiment_03) is the canonical batch: 50 independent customer-set generations with 12 customers each, four scenarios, 200 feasible solutions, and no reported plotting errors. These are samples on one city area, not independent cities. The saved map is a projected OSM road/building representation, sufficient to recompute the saved inputs offline; the original raw download cache is not published.

| Parameter | Value and provenance |
|---|---|
| Centre | Helsinki, 60.1699 N, 24.9384 E; project study area |
| Sampling square / road buffer | 2000 m / 750 m; project settings |
| Customers / seed | 12 per instance, seed 42; project settings |
| Truck / drone speed | 30 / 50 km/h; project settings, not direct paper values |
| Endurance | 1800 s; 30 min also appears in the paper, but experiments differ |
| Standard launch / recovery | 60 / 60 s; follows paper Section 5.1 |
| Fast launch / recovery | 1 / 1 s; project sensitivity scenario |
| Road access limit | 150 m; project filtering setting |
| Drone eligibility | All customers; simplifying assumption |

The paper uses mph, including a 25 mph truck in Sections 5.1–5.3. Its FSTSP Section 5.1 varies drone speeds and uses 20/40 min endurance; Section 5.2 includes 30 min in PDSTSP, and Section 5.3 explores multiple speed/endurance pairs. This repository adapts the methodology and does not replicate the paper's original parameter grid. Helsinki was used as a concrete study area; no comparative city-selection study is recorded.

## What was studied

Only launch/recovery sensitivity has been evaluated: each standard-DP instance is reoptimized with 1 s operations. Mean paired saving is 393.005 s, median 387.156 s. This is a two-scenario comparison, not a continuous response curve or evidence about speed/endurance sensitivity. Reusing preprocessing makes repeated small-instance calculations convenient; no general runtime advantage over the heuristic is claimed.

Standard DP beats the adapted heuristic in 27 cases and ties in 23 with 1e-6 s tolerance. Their feasible sets differ. The three README maps deliberately select the largest heuristic-minus-DP time gaps; the aggregate statistics cover all 50 instances. Positive percentage savings use the same instance's truck-only baseline, not a ratio of overall averages.

## Audit, recompute, and render

From an installed checkout at the repository root:

```bash
python -m tools.verify_results results/experiment_03 --read-only
python -m tools.rerun_saved --source results/experiment_03 --output results/reproduced_03
python -m tools.render_readme_routes --experiment results/experiment_03 --output docs/images/experiment_03 --instances 26 31 8
```

The first command validates the frozen batch without writing. Omitting `--read-only` writes `validation.json`. The second copies the saved map/instances into a separate new or empty output directory, updates output provenance, and recomputes every scenario offline. It never copies existing solutions. Source and output must not be nested. Rerun runtimes, environment versions, and timestamps will differ; compare delivery objectives and feasibility, not byte identity of complete result JSON.

The third command regenerates README images from existing solutions and writes only the selected documentation output. Route titles use one-based IDs. The ordinary `plot` command also refreshes reports and may prune maps outside its configured selection; use a copy to protect an archive.

## New experiments

Edit a copy of `config.json`, then choose a fresh output folder:

```bash
python -m delivery prepare --config config.json --output results/new_study
python -m delivery run --config config.json --output results/new_study
python -m delivery run --config config.json --output results/new_study --resume
```

`prepare` is optional because `run` prepares missing inputs. `--resume` rechecks and reuses saved solutions; it does not recalculate a changed model. Live OSM downloads need network access, and `map.osm_file` accepts a local OSM export covering the area and buffer. A new download may produce different roads/buildings even with the same seed. Never overwrite the canonical batch.

## Environment and historical runs

The batch manifest records Python 3.12.2 and direct package versions; [recorded dependency pins](../environment/experiment-03-requirements.txt) preserve that information. Pillow's version was captured during documentation preparation, not in the original batch manifest. This file is not a complete transitive lock. Publication preparation passed 18 tests and recomputed all 200 delivery objectives exactly on the available Windows/Python 3.12 environment. Fresh isolated dependency installation was not verified because the configured network proxy was unavailable; local package installation and wheel building used existing dependencies. Historical CPU and RAM were not recorded; current-machine details must not be retroactively attributed to that run. Cross-platform bitwise reproducibility and installation of all historical versions in a fresh environment have not been established.

Local `results/osm` has identical saved map, all 50 instances, and all delivery completion times to `experiment_03`. Configuration differs only in output folder; fingerprints and runtime/report files differ. The historical reason for rerunning is unknown. Keep it locally without publishing a duplicate batch. `validation_50` is a complete 50-instance synthetic validation; `smoke` is a one-instance synthetic check. They remain locally preserved and Git-ignored.

## Limitations and next questions

A useful next exercise is a parameter sweep over handling time, speed, or endurance, always reoptimizing and preserving paired inputs. Such results are not part of the current published evidence. To compare search quality alone, first align depot recovery and endurance conventions. Constant speeds, ignored one-way restrictions, zero service time, unrestricted parcel eligibility, and omitted battery/no-fly-zone physics limit practical interpretation.
