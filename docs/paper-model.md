# Flying Sidekick Traveling Salesman Problem (FSTSP): Mathematical Model

English is authoritative. [Русский](translations/ru/paper-model.md) · [中文](translations/zh/paper-model.md)

[Custom DP model: all 13 equations](model.md) · [Paper heuristic and implementation mapping](paper-method.md) · [Project README](../README.md)

Source: C. C. Murray, A. G. Chu, "The flying sidekick traveling salesman problem: Optimization of drone-assisted parcel delivery", *Transportation Research Part C* 54 (2015), 86–109, Section 3.2.

> **Experiment role.** This formulation provides the background for the fourth comparison scenario, whose implemented solver is the paper heuristic. The student's simplified DP is implemented separately. Use the same 50 instances of 12 customers, OSM road-time matrix (one-way restrictions ignored), depot and common vehicle parameters. For the main comparison set launch and recovery to 60 seconds each; the 1-second sensitivity setting applies only to the student's DP. These are experimental settings, not asserted paper defaults.
>
> **Algorithm versus formulation.** The equations below describe a MILP; they do not specify the paper's heuristic implementation. The default article comparison uses the paper's truck–drone heuristic. The source mapping and explicit adaptations are now documented in [paper-method.md](paper-method.md). A MILP run may provide separate small-instance validation; label the actual method and solver status, and do not claim a heuristic is proven optimal. Different rendezvous/endurance restrictions from the student's model remain explicit.
>
> **Source verification.** The heuristic in Section 3.3, Algorithms 1–5, has been checked against the local PDF for implementation; see [paper-method.md](paper-method.md). The MILP transcription below has not been fully verified and is not used as executable solver input. Before any MILP implementation, check its indices, timing conventions and big-M bound against the source. Do not infer a battery-mass or payload-dependent energy model from this summary.
>

## 1. Problem description

A set of $`c`$ customers must each be served exactly once, either by a driver-operated delivery truck or by a UAV (drone) working in coordination with the truck. Customers whose parcels are too heavy, require a signature, or have locations unsuitable for UAV landing can be served by the truck only. The truck and the UAV depart from and return to a single depot exactly once; they may travel together (the UAV is carried by the truck, saving battery) or separately.

During a delivery cycle the UAV may perform several sorties, each consisting of three nodes: a launch node, a customer served by the UAV, and a rendezvous node. A sortie starts at the depot or at a customer location where the truck driver loads the UAV (a service time $`s_L`$ may be needed to swap the battery and load the parcel). It ends at the depot or at a truck location (a service time $`s_R`$ may be needed to recover the UAV). The sortie duration may not exceed the UAV flight endurance $`e`$. **Objective:** minimize the time needed to serve all customers and return both vehicles to the depot.

### Assumptions

- The UAV serves only one customer per sortie, but the truck may serve several customers while the UAV is airborne.
- The UAV flies continuously during a sortie (it cannot land en route to save battery or wait for the truck).
- If the UAV is recovered at customer $`i`$, it may be relaunched from $`i`$; but if it was launched from $`i`$, it cannot return to the truck at $`i`$.
- A rendezvous may occur at a truck-served customer or the return depot; the truck may not revisit customer service nodes to retrieve the UAV.
- In the abstract service-node model, neither vehicle visits non-customer service nodes other than the depot, and neither revisits a customer. Road intersections and road edges may be traversed repeatedly when expanding truck arcs into real road paths; they are not additional customer visits.
- If a sortie ends at the depot, the UAV is taken out of service (it cannot be relaunched from the depot).

## 2. Notation

**Sets**

- $`C=\lbrace 1,\dots,c\rbrace `$: all customers; $`C'\subseteq C`$: UAV-eligible customers.
- The depot has two node numbers: $`0`$ (departure) and $`c+1`$ (return). $`N=\lbrace 0,1,\dots,c+1\rbrace `$.
- $`N_0=\lbrace 0,1,\dots,c\rbrace `$: nodes from which a vehicle may depart; $`N_+=\lbrace 1,\dots,c+1\rbrace `$: nodes to which a vehicle may travel.
- $`P`$: set of feasible UAV sorties $`\langle i,j,k\rangle`$ such that (i) $`i\in N_0`$; (ii) $`j\in C'\setminus\lbrace i\rbrace `$; (iii) $`k\in N_+`$, $`k\ne i`$, $`k\ne j`$, and $`s'_{ij}+s'_{jk}\le e`$.

**Parameters**

- $`s_{ij}`$: truck travel time from $`i\in N_0`$ to $`j\in N_+`$ ($`s_{ii}`$ undefined).
- $`s'_{ij}`$: UAV travel time (with $`s'_{0,c+1}\ne 0`$ allowed, covering the case of a single customer served directly from the depot).
- $`s_L`$, $`s_R`$: UAV launch preparation time and recovery time.
- $`e`$: UAV flight endurance.
- $`M`$: a sufficiently large number, no smaller than the latest time both vehicles return to the depot. An upper bound can be obtained with a nearest-neighbour truck tour: start with $`M=0`$, repeatedly add $`s_{ij}`$ to the nearest unvisited customer $`j`$, finally add the return leg to the depot.

**Decision variables**

- $`x_{ij}\in\lbrace 0,1\rbrace `$: 1 if the truck travels directly from $`i`$ to $`j`$.
- $`y_{ijk}\in\lbrace 0,1\rbrace `$: 1 if the UAV launches from $`i`$, serves customer $`j`$, and returns to the truck/depot at $`k`$.
- $`t_j\ge 0`$, $`t'_j\ge 0`$: arrival time of the truck / UAV at node $`j`$; $`t_0=t'_0=0`$.
- $`p_{ij}\in\lbrace 0,1\rbrace `$: 1 if customer $`i`$ is visited before customer $`j`$ on the truck path (irrelevant for UAV-only customers); $`p_{0j}=1`$.
- $`u_i`$, $`1\le u_i\le c+2`$: position of node $`i`$ in the truck path (subtour elimination).

<a id="equations"></a>
## 3. Mixed-integer linear program

```math
\begin{aligned}
&\min\; t_{c+1} && (1)\\
&\text{s.t.}\\
&\sum_{i\in N_0,\,i\ne j}x_{ij}+\sum_{i\in N_0,\,i\ne j}\ \sum_{k\in N_+:\langle i,j,k\rangle\in P}y_{ijk}=1 && \forall j\in C \quad (2)\\
&\sum_{j\in N_+}x_{0j}=1 && (3)\\
&\sum_{i\in N_0}x_{i,c+1}=1 && (4)\\
&u_i-u_j+1\le (c+2)(1-x_{ij}) && \forall i\in C,\ j\in N_+,\ j\ne i \quad (5)\\
&\sum_{i\in N_0,\,i\ne j}x_{ij}=\sum_{k\in N_+,\,k\ne j}x_{jk} && \forall j\in C \quad (6)\\
&\sum_{j\in C,\,j\ne i}\ \sum_{k\in N_+:\langle i,j,k\rangle\in P}y_{ijk}\le 1 && \forall i\in N_0 \quad (7)\\
&\sum_{i\in N_0,\,i\ne k}\ \sum_{j\in C:\langle i,j,k\rangle\in P}y_{ijk}\le 1 && \forall k\in N_+ \quad (8)\\
&2y_{ijk}\le \sum_{h\in N_0,\,h\ne i}x_{hi}+\sum_{l\in C,\,l\ne k}x_{lk} && \forall i\in C,\ j\in C\setminus\lbrace i\rbrace ,\ k\in N_+:\langle i,j,k\rangle\in P \quad (9)\\
&y_{0jk}\le \sum_{h\in N_0,\,h\ne k}x_{hk} && \forall j\in C,\ k\in N_+:\langle 0,j,k\rangle\in P \quad (10)\\
&u_k-u_i\ge 1-(c+2)\Big(1-\sum_{j\in C:\langle i,j,k\rangle\in P}y_{ijk}\Big) && \forall i\in C,\ k\in N_+,\ k\ne i \quad (11)\\
&t'_i\ge t_i-M\Big(1-\sum_{j}\sum_{k}y_{ijk}\Big) && \forall i\in C \quad (12)\\
&t'_i\le t_i+M\Big(1-\sum_{j}\sum_{k}y_{ijk}\Big) && \forall i\in C \quad (13)\\
&t'_k\ge t_k-M\Big(1-\sum_{i}\sum_{j}y_{ijk}\Big) && \forall k\in N_+ \quad (14)\\
&t'_k\le t_k+M\Big(1-\sum_{i}\sum_{j}y_{ijk}\Big) && \forall k\in N_+ \quad (15)\\
&t_k\ge t_h+s_{hk}+s_L\sum_{l\in C,\,l\ne k}\sum_{m\in N_+}y_{klm}+s_R\sum_{i\in N_0,\,i\ne k}\sum_{j\in C}y_{ijk}-M(1-x_{hk}) && \forall k\in N_+,\ h\in N_0,\ h\ne k \quad (16)\\
&t'_j\ge t'_i+s'_{ij}-M\Big(1-\sum_{k}y_{ijk}\Big) && \forall j\in C,\ i\in N_0,\ i\ne j \quad (17)\\
&t'_k\ge t'_j+s'_{jk}+s_R-M\Big(1-\sum_{i}y_{ijk}\Big) && \forall j\in C,\ k\in N_+,\ k\ne j \quad (18)\\
&t'_k-\big(t'_j-s'_{ij}\big)\le e+M(1-y_{ijk}) && \forall k\in N_+,\ j\in C,\ i\in N_0:\langle i,j,k\rangle\in P \quad (19)\\
&u_i-u_j\ge 1-(c+2)\,p_{ij} && \forall i\in C,\ j\in C\setminus\lbrace i\rbrace  \quad (20)\\
&u_i-u_j\le -1+(c+2)(1-p_{ij}) && \forall i\in C,\ j\in C\setminus\lbrace i\rbrace  \quad (21)\\
&p_{ij}+p_{ji}=1 && \forall i\in C,\ j\in C\setminus\lbrace i\rbrace  \quad (22)\\
&t'_l\ge t'_k-M\Big(3-\sum_{j\in C,\,j\ne l}y_{ijk}-\sum_{m\in C,\,m\ne i,l}\ \sum_{n\in N_+,\,n\ne i,k}y_{lmn}-p_{il}\Big) && \forall i\in N_0,\ k\in N_+\setminus\lbrace i\rbrace ,\ l\in C\setminus\lbrace i,k\rbrace  \quad (23)\\
&t_0=0 && (24)\\
&t'_0=0 && (25)\\
&p_{0j}=1 && \forall j\in C \quad (26)\\
&x_{ij}\in\lbrace 0,1\rbrace  && \forall i\in N_0,\ j\in N_+,\ j\ne i \quad (27)\\
&y_{ijk}\in\lbrace 0,1\rbrace  && \forall \langle i,j,k\rangle\in P \quad (28)\\
&1\le u_i\le c+2 && \forall i\in N_+ \quad (29)\\
&t_i\ge 0 && \forall i\in N \quad (30)\\
&t'_i\ge 0 && \forall i\in N \quad (31)\\
&p_{ij}\in\lbrace 0,1\rbrace  && \forall i\in N_0,\ j\in C\setminus\lbrace i\rbrace  \quad (32)
\end{aligned}
```

<a id="explanations"></a>
## 4. Explanation of each equation

**Objective and truck routing**

- **(1)** Minimizes the truck's arrival time at the final depot $`t_{c+1}`$. Constraints (14)–(15) tie it to the UAV return time, so this equals $`\min\max\lbrace t_{c+1},t'_{c+1}\rbrace `$.
- **(2)** Every customer is visited exactly once, either by the truck or by the UAV.
- **(3)** The truck leaves the depot exactly once.
- **(4)** The truck returns to the depot exactly once.
- **(5)** Truck subtour elimination (MTZ-type); bounds on $`u_i`$ are given by (29).
- **(6)** Flow conservation: a truck entering customer $`j`$ must also leave it.

**UAV sortie structure**

- **(7)** The UAV may launch from any node (including the depot) at most once.
- **(8)** The UAV may be recovered at any node (including the final depot) at most once.
- **(9)** If the UAV launches from customer $`i`$ and is recovered at $`k`$, the truck must visit both $`i`$ and $`k`$.
- **(10)** If the UAV launches from the depot and is recovered at $`k`$, the truck must visit $`k`$.
- **(11)** If the UAV launches from customer $`i`$ and is recovered at $`k`$, the truck visits $`i`$ before $`k`$.

**Time synchronization**

- **(12)–(13)** Force $`t'_i=t_i`$ at launch node $`i`$: truck and UAV are at the node at the same time (they may leave the depot at different times).
- **(14)–(15)** Force $`t'_k=t_k`$ at the recovery node $`k`$.
- **(16)** Truck arrival time at $`k`$: arrival at $`h`$ + travel $`s_{hk}`$ + launch time $`s_L`$ if the UAV launches from $`k`$ + recovery time $`s_R`$ if the UAV is recovered at $`k`$. Non-binding if the truck does not travel $`h\to k`$.
- **(17)** If the UAV launches from $`i`$, its arrival at $`j`$ includes the flight time $`s'_{ij}`$ (launch time is not added here because (12)–(13) force $`t'_i=t_i`$ and (16) already contains $`s_L`$).
- **(18)** If the UAV is recovered at $`k`$, its effective arrival time includes flight $`j\to k`$ plus recovery time $`s_R`$. Without it, (16) could charge the recovery time to the truck before the UAV actually arrives. Example: truck could reach $`k`$ at 9, UAV at 11, $`s_R=1`$; the correct synchronized time is 12.
- **(19)** Endurance: the elapsed time from departure from $`i`$ (i.e. $`t'_j-s'_{ij}`$) to arrival at $`k`$ must not exceed $`e`$; active only when $`y_{ijk}=1`$.

**Ordering and consistency of sorties**

- **(20)–(21)** Define $`p_{ij}`$ through the truck ordering variables $`u`$: $`p_{ij}=1`$ iff $`u_i<u_j`$.
- **(22)** For any two customers, one is visited before the other.
- **(23)** Sorties may not overlap: if the UAV launched from $`i`$ is recovered at $`k`$ and later launches from $`l`$ (with $`p_{il}=1`$), the launch time at $`l`$ cannot precede the return time at $`k`$. Requires $`p_{0l}=1`$ from (26).

**Initial conditions and variable domains**

- **(24)–(25)** Both vehicles start at time 0.
- **(26)** The depot node 0 precedes all customers.
- **(27)–(28), (32)** Binary variables $`x`$, $`y`$, $`p`$.
- **(29)** Bounds for the position variable $`u`$.
- **(30)–(31)** Non-negative arrival times.

## 5. Remarks

The model is NP-hard (it generalizes the TSP). The authors report that MILP solvers may need hours even for 10-customer instances, so they propose a "route-and-reassign" heuristic: solve a TSP for the truck, then iteratively move UAV-eligible customers to UAV sorties when the net time savings is positive.
