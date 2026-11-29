# Paper model and implementation

English is authoritative. [Russian](translations/ru/paper-method.md) · [Chinese](translations/zh/paper-method.md)

## Equation overview

The FSTSP MILP minimizes final return time. Binary truck arcs $`x_{ik}`$ and drone sorties $`y_{ijk}`$ assign each customer exactly once: $`\sum_i x_{ij}+\sum_{i,k}y_{ijk}=1`$, over feasible arcs/sorties. Flow constraints connect departure and return; order variables eliminate subtours. Time variables with big-M implications enforce travel and synchronized handling. Endurance bounds and sortie-order constraints prevent excessive duration and overlapping use of the single drone. The program does not solve this MILP. The [full mathematical model](paper-model.md) includes all 32 numbered equations, notation, and explanations, with its original verification caveat retained.

## Heuristic mapping

### Mapping the implementation to the paper

Source: the author-hosted PDF *The Flying Sidekick Traveling Salesman Problem: Optimization of Drone-Assisted Parcel Delivery*, Murray & Chu (2015), Section 3.3, printed pages 94–97 (PDF pages 9–12). Algorithms 1–5 were checked, rather than relying only on the previous MILP transcription. Author's version: https://www.chasemurray.com/wp-content/uploads/2016/04/The_Flying_Sidekick_TSP.pdf .

The fourth scenario is FSTSP, not the PDSTSP in Section 4. It is a heuristic; optimality is not claimed. The implementation decisions below were recorded before coding the solver.

| Source | Implementation in `delivery/solvers/article.py` |
|---|---|
| Algorithm 1: initial TSP, Cprime, enumeration of customers/subroutes, best positive improvement | `solve_article`: exact initial TSP, candidate set, global choice of the highest score |
| Algorithm 2: removal savings limited by waiting for an existing drone | `removal_saving` |
| Algorithm 3: relocate a truck customer into a subroute with an active drone | Enumerate adjacent nodes and check the new timing/duration |
| Algorithm 4: launch and recovery in a free subroute | Enumerate all ordered endpoint pairs; include launch, waiting and recovery costs |
| Algorithm 5: update the route, subroutes and times; remove launch, recovery and drone-customer nodes from Cprime | `apply_drone`: remove the customer, split the free subroute and fix its boundaries |

Common experimental adaptations:

- Replace the Manhattan metric of the paper's test instances with one actual bidirectional OSM road network for all methods. This adapts geographic inputs; it is not a new heuristic.
- All 12 parcels are assumed drone-eligible; actual masses, signature requirements and landing suitability are unknown. No battery mass or energy equations are invented. Saved instances include `drone_eligible`, which the article method respects.
- Solve the initial TSP exactly with Held–Karp. The paper allows different `solveTSP` implementations; this substep does not require MILP.
- The departure and return depots are distinct logical nodes at one physical location. For serialization, the return depot is represented by 0 in the last subroute. The drone may be recovered at that depot; relaunch after returning is prohibited.
- Operations at the depot and at customers have the same experiment-defined durations. Launch and recovery block the truck. Service at road access has zero additional duration; this is an assumption, not a measured handover rate inside a building.
- Use the shared physical segment calculation `launch + max(truck, flight) + recovery`. For the article method, endurance constrains `max(truck, flight) + recovery`; for the student's DP, it constrains `max(truck, flight)`. Waiting consumes drone endurance in both cases. The article convention accounts for `s_R` in effective return time (equations 18–19); initial launch does not consume flight endurance.
- In Algorithm 2, effective times are normalized to the end of launch. After removing a customer, `t_prime[b] - (t[a] + flight + recovery)` reduces to `truck_after_removal - flight`. Retain the conservative score `min(detour_saving, truck_after_removal - flight)`, even when negative; do not replace it with complete local optimization.
- In Algorithm 3, relocation within the same subroute is evaluated after removing the customer; also check the original conservative duration condition with the insertion cost added. Existing sortie boundaries remain fixed.
- After each candidate modification, additionally recompute the entire physical timeline and check every sortie. Reject infeasible moves and moves that do not actually improve completion time. This explicit safeguard may produce a different result from literal pseudocode in boundary cases; label the result `Murray–Chu route-and-reassign, feasibility-checked adaptation`.
- If the configurable iteration limit is reached, return a feasible solution with status `iteration_limit`, not “optimal” or “fully converged.” Resolve ties deterministically by customer/subroute order.

The result is not a solution of the paper's MILP and does not claim bit-for-bit reproduction of the authors' code. The original models may have different feasible sets; the plot compares the resulting times under the explicitly listed assumptions.
