# Program architecture

English is authoritative. [Русский](translations/ru/architecture.md) · [中文](translations/zh/architecture.md)

## Data flow

`config → map and customers → travel-time matrices → four solvers/scenarios → independent replay → saved solutions → tables and plots`

- `delivery/config.py`: defaults, JSON merge, parameter validation. Internal units are metres and seconds, with km/h converted to m/s.
- `delivery/geo.py`: OSM download/cache/local import, metric projection, bidirectional graph, building filtering, customer sampling, road access projection, shortest road paths, and drone matrices. Customers are sampled in distinct usable buildings inside the study square; buildings too far from the road are excluded. The code samples a building then a point inside it, rather than sampling uniformly over total building area.
- `delivery/models.py`: `Instance`, `Move`, and `Solution`. A move stores a truck node list, optional drone customer, and handling times. Node 0 is the physical depot.
- `delivery/solvers/simple_dp.py`: `RouteTable` computes Held–Karp paths for starts/subsets/endpoints; `StudentDP` precomputes the best drone assignment for each joint segment and solves the remaining-subset recursion. Bit masks represent sets, Numba compiles loops, and backtracking recovers the selected actions. Tables are shared between standard and fast handling.
- `delivery/solvers/article.py`: independent route-and-reassign heuristic from an exact TSP. No custom DP is invoked inside this solver.
- `delivery/validation.py`: reconstructs timing and service independently of objective tables; verifies exactly-once coverage and model-specific endurance. Instance validation checks building containment, road paths, and time matrices.
- `delivery/experiment.py`: reproducible input preparation, configuration fingerprint, four scenarios, checkpoints, aggregate export, and plot orchestration.
- `delivery/plots.py`: road-accurate truck geometry, straight drone sorties, route maps, and paired box plots.
- `delivery/__main__.py`: `prepare`, `run`, `demo`, `plot`. `run_experiment.py` is a compatibility wrapper; installed `truck-drone` calls the same entry point.

## Output contract

| Path | Meaning |
|---|---|
| `effective_config.json` | Actual experiment settings |
| `manifest.json` | Configuration fingerprint, input provenance, Python/package versions |
| `map.json`, `instances/NNN.json` | Frozen geometry and customer/time-matrix inputs |
| `solutions/NNN_scenario.json` | Objective, status, moves, assignments, and replayed timeline |
| `results.csv`, `results.json` | One row per instance/scenario, delivery time, runtime, savings |
| `summary.json` | Means, medians, quartiles, paired handling-time sensitivity |
| `jit_timing.json` | Compilation warm-up, excluded from solver runtime |
| `routes/`, `plots/` | Selected route maps and aggregate figures |
| `run_status.json`, `plot_errors.json` | Batch completion and rendering failures |

`percentage_change = 100 * (truck_only - scenario) / truck_only`; positive means time saved. Delivery completion time is not computational runtime. Shared preprocessing must be considered when comparing computation costs.

## Checkpoints and tools

Existing nonempty outputs cannot be silently reused with incompatible settings. `--resume` replays and reuses saved solutions; it does not recompute them. Plot settings can be changed without changing physical inputs. The `plot` command regenerates reports and may prune route maps outside the configured selection, so run it on a copy if preserving an archive.

- `python -m tools.verify_results PATH --read-only`: audit without writing. Without the flag, writes `validation.json`.
- `python -m tools.rerun_saved --output PATH`: copy frozen inputs into a separate empty folder and recompute offline.
- `python -m tools.render_readme_routes`: render comparisons from saved solutions; `--experiment`, `--output`, and `--instances` select inputs and targets.
- `python -m tools.check_docs`: validate local Markdown targets, explicit anchors, and ignore rules.
- `python -m tools.check_osm_connection`: diagnose network access; separate from offline tests.

## Tests and publication

Run `python -m unittest discover -s tests -v`. Tests compare small exact problems with independent enumeration, check model boundaries, road geometry, and reporting. GitHub Actions is configured for Python 3.12 on Windows and Ubuntu; its remote result is only known after pushing.

English source documents live under `docs/`; complete translations are under `docs/translations/ru/` and `docs/translations/zh/`. `local_archive/` contains preserved historical documents, translation scripts, and the paper PDF locally and is ignored by Git. Runtime caches, the virtual environment, and noncanonical experiments are also ignored. The repository folder need not be renamed to install the package; the intended GitHub/project name is `truck-drone-delivery-dp`.
