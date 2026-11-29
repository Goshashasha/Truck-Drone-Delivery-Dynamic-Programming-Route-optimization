# truck-drone-delivery-dp

An educational project from **SCUT, autumn 2026**, for students working on similar optimization assignments. Goshashasha developed the custom model and experiment design; the code was generated with AI assistance from that model, its description, and the assignment. This is one possible learning example, not an official course solution or a claim of a novel research algorithm.

**Languages:** English (authoritative) · [Русский](docs/translations/ru/README.md) · [中文](docs/translations/zh/README.md)

**Learning path:** [assignment](docs/assignment/project-guide.pdf) → [model](docs/model.md) → small offline demo below → [architecture](docs/architecture.md) → [reproduce results](docs/experiments.md).

The assignment requires a meaningful decision, a model, a suitable method, a numerical comparison, sensitivity or an extension, and insight. It explicitly does not require a new optimization algorithm. This project studies customer assignment/routing and handling-time sensitivity, not optimal battery size or speed.

This project investigates when a drone can reduce urban parcel delivery time. It compares a truck-only route, a custom exact dynamic programming model, and an implementation of the Murray–Chu heuristic on identical customer sets. A separate sensitivity experiment measures the effect of drone launch and recovery times.

**Detailed mathematical references**

| Document | Contents |
|---|---|
| [Custom truck–drone DP model](docs/model.md) | Full formulation, notation, equations (1)–(13), explanations, and assumptions |
| [Paper FSTSP mathematical model](docs/paper-model.md) | Full MILP transcription, notation, equations (1)–(32), and equation explanations |
| [Paper heuristic implementation](docs/paper-method.md) | Algorithms 1–5 mapping and explicit implementation adaptations |

## Contents

- [The delivery problem](#problem)
- [The paper's approach and the FSTSP model](#article)
- [The custom model and its equations](#dp)
- [Route comparisons from experiment_03](#examples)
- [How the program works](#code)
- [Running the project and reading outputs](#run)

<a id="problem"></a>
## 1. The delivery problem

A truck must deliver parcels to customers and return to its depot. Road detours can make some addresses expensive to visit. A drone can fly directly to such a customer while the truck serves other customers, then meet the truck farther along its route.

Flight speed alone does not guarantee a benefit. Launch and recovery take time, either vehicle may have to wait, and drone endurance is limited. The problem therefore requires joint decisions about visit order, customer assignment, and launch and rendezvous locations. The objective is to minimize the completion time of all deliveries and the return to the depot.

The project uses real OpenStreetMap roads and buildings. The road graph is made bidirectional, ignoring one-way restrictions. This is an experimental simplification; the computed routes are not turn-by-turn navigation instructions.

<a id="article"></a>
## 2. The paper's approach and the FSTSP model

The project builds on C. C. Murray and A. G. Chu, *The Flying Sidekick Traveling Salesman Problem: Optimization of Drone-Assisted Parcel Delivery* (2015). The [author-hosted paper](https://www.chasemurray.com/wp-content/uploads/2016/04/The_Flying_Sidekick_TSP.pdf) presents the FSTSP formulation and an approximate solution procedure ([DOI](https://doi.org/10.1016/j.trc.2015.03.005)). This project studies FSTSP with one truck and one accompanying drone.

Each customer is served exactly once by one vehicle. The drone carries one parcel per sortie; the truck may serve several customers during that flight. A sortie has three nodes: launch, drone customer, and rendezvous. Another sortie can start after recovery. In the paper's approach, recovery at the final depot is also allowed.

### Overview of the MILP equations

The paper formulates a mixed-integer linear program. Let $`C`$ be the customers, with $`0`$ and $`n+1`$ representing departure and return at the same physical depot. Binary variables $`x_{ik}`$ select truck arcs, and $`y_{ijk}`$ select drone sorties. Variables $`t_i,t'_i`$ describe timing; $`u_i,p_{ik}`$ describe visit order.

| Equation group | Purpose |
|---|---|
| Objective $`\min t_{n+1}`$ | Minimize route completion time |
| $`\sum_i x_{ij}+\sum_{i,k}y_{ijk}=1`$, $`j\in C`$ | Serve each customer exactly once; sums range over eligible arcs and sorties |
| Departure, return, and flow conservation | Form a truck route from the departure depot to the return depot |
| Order constraints on $`u_i,p_{ik}`$ | Eliminate disconnected subtours and order launches and recoveries |
| Links between $`x`$ and $`y`$ | Allow launches and recoveries only where the truck is present |
| Timing constraints with a sufficiently large $`M`$ | Activate travel and synchronization constraints for selected arcs and sorties |
| Drone endurance | Bound sortie duration, including waiting |
| Nonoverlapping sorties | Prevent the single drone from executing simultaneous assignments |

This is a structural overview rather than a complete executable MILP. The [paper-method notes](docs/paper-method.md) explain the equation groups and the implementation mapping. The [full MILP transcription, notation, and equation explanations](docs/paper-model.md) are provided separately; its verification caveat is retained. The program **does not solve the paper's MILP**.

### Implemented paper heuristic

The `article` scenario implements the route-and-reassign heuristic from Section 3.3, Algorithms 1–5. It starts with a truck TSP route, evaluates customer removals and relocations, including drone assignments, and selects the best positive improvement. Subroutes are updated, and boundaries of active sorties are fixed. The procedure stops when no improvement remains or the iteration limit is reached.

The initial TSP is solved exactly in this project. Every proposed modification is also checked against the complete physical timeline, feasibility conditions, and actual time improvement. The result is a feasibility-checked adaptation of the heuristic, without a proof of FSTSP optimality. [Implementation correspondence and adaptations](docs/paper-method.md) are documented separately.

The physical duration of a joint segment is

```math
B=s_L+\max(T_{truck},T_{flight})+s_R.
```

The maximum accounts for waiting by the earlier arrival. In the paper implementation, endurance is checked as $`\max(T_{truck},T_{flight})+s_R\le e`$; launch preparation is excluded from endurance.

<a id="dp"></a>
## 3. The custom model and its equations

The custom simplified model was developed to select joint delivery actions exactly on small instances and investigate the impact of drone handling time. DP considers feasible partitions into delivery segments and optimizes their continuation, rather than relying on a sequence of local improvements. Its result is optimal **under its own assumptions**.

### Shared inputs and the truck-only model

Let $`C=\lbrace 1,\ldots,n\rbrace `$, with depot $`0`$, road access point $`a_i`$, and customer location $`b_j`$ inside a building. The implementation uses metres and seconds, converting speeds from km/h to m/s:

```math
t^T_{ik}=d_G(a_i,a_k)/v_T,\qquad
 t^{out}_{ij}=\|a_i-b_j\|/v_D,\qquad
 t^{in}_{jk}=\|b_j-a_k\|/v_D.
```

Truck travel follows shortest paths in the road graph. Drone travel follows straight lines from the launch access point to the customer, then to the rendezvous access point. Additional customer service time is assumed to be zero.

The `truck_only` baseline solves the traveling salesman problem exactly. Let $`H_i(A,k)`$ be the shortest travel time from $`i`$, visiting all customers in $`A`$ and ending at $`k\in A`$:

```math
H_i(\lbrace k\rbrace ,k)=t^T_{ik},
```
```math
H_i(A,k)=\min_{q\in A\setminus\lbrace k\rbrace }\big[H_i(A\setminus\lbrace k\rbrace ,q)+t^T_{qk}\big],
```
```math
T_{truck}=\min_{k\in C}\big[H_0(C,k)+t^T_{k0}\big].
```

The first two equations are the Held–Karp subset recurrence. The last closes the tour by returning to the depot. The joint delivery DP reuses these path tables.

### Joint delivery equations

Let $`S`$ be the served customers, $`U=C\setminus S`$ the remaining customers, and $`i`$ the current shared position of the truck and drone. The best truck path through customers $`\Lambda`$, ending at customer $`k`$, is

```math
P(i,\Lambda,k)=H_i(\Lambda\cup\lbrace k\rbrace ,k),\qquad P(i,\varnothing,k)=t^T_{ik}.
```

For a sortie serving $`j`$ and meeting the truck at another customer $`k`$:

```math
f_{ijk}=t^{out}_{ij}+t^{in}_{jk},\qquad
h_{ij\Lambda k}=\max\lbrace P(i,\Lambda,k),f_{ijk}\rbrace ,
```
```math
h_{ij\Lambda k}\le e,\qquad
B_{ij\Lambda k}=s_L+h_{ij\Lambda k}+s_R.
```

Here $`f`$ is flight time, $`h`$ is time until rendezvous including waiting, and $`B`$ is the complete joint action duration. In the custom model, endurance bounds $`h`$, excluding launch and recovery.

A drone segment is considered only if it produces a positive saving:

```math
P(i,\Lambda\cup\lbrace j\rbrace ,k)-B_{ij\Lambda k}>0.
```

Both alternatives have the same served customers and endpoints. This filter preserves optimality within this model: an unprofitable joint segment can be replaced with truck-only service.

Let $`\Omega(S,i)`$ contain the feasible triples $`(j,\Lambda,k)`$, where $`j,k\in U`$, $`j\ne k`$, and $`\Lambda\subseteq U\setminus\lbrace j,k\rbrace `$. The minimum remaining completion time satisfies

```math
F(S;i)=\min\left\lbrace
\begin{aligned}
&\min_{k\in U}\left[t^T_{ik}+F(S\cup\lbrace k\rbrace ;k)\right],\\
&\min_{(j,\Lambda,k)\in\Omega(S,i)}\left[B_{ij\Lambda k}+F(S\cup\lbrace j,k\rbrace \cup\Lambda;k)\right]
\end{aligned}
\right\rbrace .
```

The first alternative serves a customer by truck while carrying the drone. The second serves $`j`$ by drone and $`\Lambda`$ and $`k`$ by truck in parallel. The terminal condition and final answer are

```math
F(C;i)=t^T_{i0},\qquad T=F(\varnothing;0).
```

The [custom model notes](docs/model.md) provide further equation explanations.

### Scope of the comparison

The custom DP allows rendezvous only at a previously unserved truck customer and prohibits drone recovery at the depot. The last customer is therefore served by truck. The paper implementation allows recovery at the final depot and includes recovery time in its endurance constraint. All experimental customers are considered drone-eligible; parcel mass and energy consumption are not modeled separately.

Differences in results therefore reflect both the search procedure and the feasible solution sets. A DP status of `optimal` does not establish optimality for the original FSTSP. Subset enumeration grows exponentially, so the implementation targets small instances.

<a id="examples"></a>
## 4. Route comparisons from experiment_03

The saved [experiment](results/experiment_03) contains 50 sets of 12 customers and 200 feasible solutions. The study area is a 2 × 2 km square in central Helsinki, with a 750 m road buffer and seed 42. Truck and drone speeds are 30 and 50 km/h; drone endurance is 1800 s. Standard launch and recovery each take 60 s; in `simple_dp_fast`, each takes 1 s. All scenarios share the same input data for each instance.

Parameter provenance: 60 s launch/recovery follows Section 5.1 of the paper. The 30/50 km/h speeds are project settings, not the paper's speed values, which are stated in mph. A 30 min endurance appears in the paper's experiments, but this is not a replication of its original instance design. The 1 s setting is a sensitivity scenario; no other parameter sensitivity has been evaluated here.

### Overall results

| Scenario | Mean completion time, min | Median, min |
|---|---:|---:|
| Truck only | 18.163 | 17.934 |
| Custom DP, 60 + 60 s | 17.388 | 17.107 |
| Custom DP, 1 + 1 s | 10.838 | 10.980 |
| Paper heuristic, 60 + 60 s | 17.695 | 17.405 |

Source: [summary.json](results/experiment_03/summary.json). The mean paired saving from faster handling in DP is 393.01 s. This measures parameter sensitivity, not algorithm performance under identical conditions. Standard DP beats the adapted heuristic in 27 paired cases and ties in 23 (tolerance 1e-6 s); differing feasible sets prevent interpreting these differences as an FSTSP optimality gap.

![Distribution of delivery completion times](results/experiment_03/plots/delivery_time.png)

### Reading the route comparisons

The three cases below have the largest `article − simple_dp` gaps among all 50 instances. IDs match the zero-based `instance_id` in the data. Times are in seconds; parentheses give the number of drone customers.

| Instance | Truck only | DP | Fast DP | Paper heuristic | Paper − DP |
|---|---:|---:|---:|---:|---:|
| 26 | 1285.20 (0) | 1079.36 (3) | 725.36 (3) | 1225.13 (2) | 145.77 |
| 31 | 1036.99 (0) | 946.60 (2) | 650.71 (5) | 1036.99 (0) | 90.39 |
| 8 | 1103.76 (0) | 1020.72 (2) | 658.77 (4) | 1103.76 (0) | 83.04 |

Source: [results.csv](results/experiment_03/results.csv). Full routes and timelines are available in [solutions](results/experiment_03/solutions).

Each comparison uses the same geography and customer labels across its four panels: **top left: truck only; top right: standard DP; bottom left: fast DP; bottom right: paper heuristic**. Blue solid lines follow truck road paths; green dashed lines show drone sorties; the yellow star marks the depot, and red squares mark customers. A drone sortie connects a truck launch point, its assigned customer, and a later truck rendezvous point. The panels show final routes, not intermediate iterations of the algorithms. Map titles use one-based numbering: Instance 027, 032, and 009 correspond to data IDs 26, 31, and 8.

### Instance 26: optimizing several joint segments

![Four route plans for instance 26](docs/images/experiment_03/026_comparison.png)

Standard DP saves 16.02% relative to truck-only delivery; the heuristic saves 4.67%. In the [DP solution](results/experiment_03/solutions/026_simple_dp.json), the truck performs these joint segments:

| Step | Truck path | Parallel drone sortie |
|---|---|---|
| 1 | `0 → 3 → 11 → 5` | `0 → 4 → 5` |
| 2 | `5 → 12` | `5 → 9 → 12` |
| 3 | `12 → 10 → 7 → 8 → 6 → 2` | `12 → 1 → 2` |
| 4 | `2 → 0` | Drone carried on truck |

For example, during the first sortie, the truck serves customers 3 and 11 before meeting the drone at 5. The three sorties illustrate why the drone assignment and the truck's customer subset must be chosen together. Compare the two right-hand panels to see the different assignments selected by DP and the heuristic.

Full-size maps: [truck](docs/images/experiment_03/026_truck_only.png), [DP](docs/images/experiment_03/026_simple_dp.png), [fast DP](docs/images/experiment_03/026_simple_dp_fast.png), [heuristic](docs/images/experiment_03/026_article.png).

### Instance 31: the local heuristic finds no improvement

![Four route plans for instance 31](docs/images/experiment_03/031_comparison.png)

The [paper heuristic](results/experiment_03/solutions/031_article.json) retains the initial TSP completion time without drone sorties. [Standard DP](results/experiment_03/solutions/031_simple_dp.json) finds two sorties and saves 8.72%. With fast handling, the optimal number of sorties increases to five, saving 37.25% relative to truck-only delivery. The bottom-left panel shows how changing handling time changes the delivery plan itself, rather than merely shortening a fixed schedule.

Full-size maps: [truck](docs/images/experiment_03/031_truck_only.png), [DP](docs/images/experiment_03/031_simple_dp.png), [fast DP](docs/images/experiment_03/031_simple_dp_fast.png), [heuristic](docs/images/experiment_03/031_article.png).

### Instance 8: handling costs limit drone use

![Four route plans for instance 8](docs/images/experiment_03/008_comparison.png)

The heuristic again retains the initial truck-only route. Standard DP saves 7.52%, while fast DP saves 40.32%; drone customers increase from two to four. Compare the upper-right and lower-left panels: reducing handling costs makes additional joint actions worthwhile. These cases illustrate limitations of local search on the saved data, without proving DP superior for every FSTSP formulation.

Full-size maps: [truck](docs/images/experiment_03/008_truck_only.png), [DP](docs/images/experiment_03/008_simple_dp.png), [fast DP](docs/images/experiment_03/008_simple_dp_fast.png), [heuristic](docs/images/experiment_03/008_article.png).

The additional documentation maps are rendered from saved solutions, without rerunning optimization or changing experimental inputs. Reproduce them with `python -m tools.render_readme_routes` from the project root. The original [route folder](results/experiment_03/routes) contains the first five instances; its one-based folder `instance_001` corresponds to `instance_id=0`.

<a id="code"></a>
## 5. How the program works

1. **Configuration.** [config.json](config.json) defines geography, instance counts, seed, vehicles, handling times, and plot styling. [delivery/config.py](delivery/config.py) loads and validates these parameters.
2. **Geography.** [delivery/geo.py](delivery/geo.py) loads OSM from the network, cache, or a local file; projects coordinates into metres; builds the bidirectional road graph; and samples customers inside buildings. Customer and road access coordinates are stored separately. Truck and drone travel-time matrices are then constructed.
3. **Saved inputs.** [delivery/experiment.py](delivery/experiment.py) saves the map, instances, effective configuration, and a manifest containing a configuration fingerprint. These preserve identical input data and prevent incompatible experiments from being mixed.
4. **Exact solvers.** In [delivery/solvers/simple_dp.py](delivery/solvers/simple_dp.py), `RouteTable` computes Held–Karp tables and the baseline TSP. `StudentDP` precomputes joint segment costs and solves the recurrence. Sets use bit masks, and Numba compiles the computational loops. Both handling scenarios reuse shared tables but optimize their solutions separately. Backtracking reconstructs truck paths and drone assignments.
5. **Heuristic.** [delivery/solvers/article.py](delivery/solvers/article.py) independently implements the paper's route-and-reassign procedure from the same initial TSP. It returns `heuristic`, or `iteration_limit` when the configured cap is reached.
6. **Validation.** [delivery/validation.py](delivery/validation.py) independently replays the timeline and checks customer service, segment consistency, and drone endurance. Saved solutions are also rechecked when resuming.
7. **Reporting.** [delivery/plots.py](delivery/plots.py) creates route maps and box plots. The experiment writes individual solution JSON files, aggregate results, and summary statistics. JIT warm-up is excluded from solver runtime; shared preprocessing is recorded separately as `shared_preprocessing_s`.

Reported percentage savings are

```math
100\,(T_{truck}-T_{scenario})/T_{truck}.
```

Positive values mean less delivery time. Solver runtime and delivery completion time are different quantities; computational comparisons should also account for preprocessing.

<a id="run"></a>
## 6. Running the project and reading outputs

Use **Python 3.12**, the locally verified version. The package declares Python >=3.12; other versions have not been locally validated. Run commands from the repository root.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

If PowerShell activation is unavailable, substitute `.\.venv\Scripts\python.exe` for `python`. The installed `truck-drone` command is an alias for `python -m delivery`. `run_experiment.py` remains a compatibility wrapper.

Start with a five-customer synthetic offline example:

```bash
python -m delivery demo --runs 1 --customers 5 --output results/my_demo
```

It runs and validates all four scenarios, writing routes and result tables. Its geography is synthetic, not Helsinki. The first run includes Numba compilation.

Audit the published experiment without changing its files:

```bash
python -m tools.verify_results results/experiment_03 --read-only
python -m unittest discover -s tests -v
python -m tools.check_docs
```

For new experiments, edit `config.json` and choose a new output directory:

```bash
python -m delivery run --config config.json --output results/my_experiment
python -m delivery run --config config.json --output results/my_experiment --resume
python -m tools.render_readme_routes
```

`--resume` validates and reuses saved solutions; it does not recompute them. The configuration defaults to `results/osm`, a historical local run, so an explicit `--output` avoids collisions. Initial OSM downloads require network access; `map.osm_file` supports local map input. Fresh downloads can change and are not exact reproductions of the saved snapshot.

For an offline rerun of the saved instances into a new directory, see [experiment instructions](docs/experiments.md). Other parameters are configurable but have not been studied in the published sensitivity experiment. Only `experiment_03` is intended for Git; the other local result folders are preserved and ignored.

| Output file or directory | Contents |
|---|---|
| `effective_config.json`, `manifest.json` | Actual settings and provenance |
| `map.json`, `instances/` | Map and reproducible customer sets |
| `solutions/` | Routes, drone assignments, statuses, and timelines |
| `results.csv`, `results.json` | Completion times, savings, and computational costs |
| `summary.json` | Means, medians, quartiles, and sensitivity |
| `routes/`, `plots/` | Route maps and aggregate plots |
| `run_status.json`, `plot_errors.json` | Run completeness and plotting errors |

Exact subset DP grows exponentially; the configuration permits at most 15 customers, without a measured runtime guarantee. The model assumes constant speeds, zero additional service time, and drone-eligible parcels. Payload, weather, no-fly zones, and battery energy/weight are not modeled. Conclusions apply to these generated instances on one study area.

Original code and documentation: [MIT license](LICENSE), copyright 2026 Goshashasha. OSM-derived data and the course PDF retain their own terms: [third-party notices](THIRD_PARTY_NOTICES.md). Maps: © OpenStreetMap contributors.

Questions and corrections are welcome through issues or pull requests. For a bug report, include the command, configuration, and what went wrong; for code changes, run the tests described above.

**AI use:** implementation was generated with AI assistance from the author's model, description, and assignment; repository preparation and documentation also used ChatGPT/Codex. Students remain responsible for understanding and checking reused work.
