# Truck–Drone Delivery Model (simplified FSTSP, DP)

[Full paper MILP: equations (1)–(32)](paper-model.md#equations) · [Paper heuristic implementation](paper-method.md)

English is authoritative. [Russian](translations/ru/model.md) · [Chinese](translations/zh/model.md)

This is the implemented custom model, not the paper MILP. Its equations use hours and kilometres; code and saved inputs use seconds and metres. Convert consistently at the boundary.


## 1. Model description

The student's own simplified truck-and-drone delivery model, developed using lecture material after studying Murray & Chu (2015), and solved by dynamic programming over subsets. It is distinct from the paper's formulation and algorithm. The truck and the drone start at the depot (node 0). At each step the truck, standing at node $`i`$, makes one of two moves:

1. Drives to customer $`k`$ with the drone carried on the truck (no drone sortie).
2. Launches the drone $`i\to j\to k`$ (serving customer $`j`$) while the truck itself drives from $`i`$ to $`k`$ through an arbitrary subset $`\Lambda`$ of unserved customers (possibly empty) and serves customer $`k`$ at the rendezvous point.

The duration of a drone move is preparation time + time until the meeting + recovery time, where the time until the meeting is the larger of the truck time and the drone time (whoever arrives first waits). Drone endurance bounds the flight including waiting. A drone move is considered only if it is faster than the truck serving the same set of customers alone ($`\mathrm{diff}>0`$). Customer weight is not modelled: every customer may be served by the drone.

**Notation**

- $`C`$: customers; $`N=\lbrace 0,1,\dots,m\rbrace `$: all nodes; $`S`$: served customers; $`U=C\setminus S`$: unserved customers.
- $`p_d`$, $`r_d`$: drone preparation (launch) time and recovery time [h].
- $`v_d`$, $`v_t`$: drone and truck speeds [km/h]; $`e_d`$: drone endurance [h].
- $`(x_i,y_i)`$: coordinates of node $`i`$.
- $`P(i,X,k)`$: travel time of the shortest truck route from $`i`$ to $`k`$ visiting all customers of set $`X`$.

<a id="equations"></a>
## 2. System of equations

```math
\begin{aligned}
&l_{ij}=d_{G_{\mathrm{und}}}(a_i,a_j), \qquad t_t^{ij}=\frac{l_{ij}}{v_t} && (1)\\
&L_d^{ij}=\sqrt{(x_i-x_j)^2+(y_i-y_j)^2}, \qquad t_d^{ij}=\frac{L_d^{ij}}{v_d} && (2)\\
&P(i,X,k)=\min_{\sigma\in\mathrm{Perm}(X)}\Big[t_t^{i\sigma_1}+\sum_{s=1}^{|X|-1}t_t^{\sigma_s\sigma_{s+1}}+t_t^{\sigma_{|X|}k}\Big],\quad P(i,\varnothing,k)=t_t^{ik} && (3)\\
&f_{ijk}=t_d^{ij}+t_d^{jk} && (4)\\
&h_{ij\Lambda k}=\max\big(P(i,\Lambda,k),\ f_{ijk}\big) && (5)\\
&h_{ij\Lambda k}\le e_d && (6)\\
&B_{ij\Lambda k}=p_d+h_{ij\Lambda k}+r_d \;=\; T_{join} && (7)\\
&T_{truck}=P\big(i,\Lambda\cup\lbrace j\rbrace ,k\big) && (8)\\
&\mathrm{diff}=T_{truck}-T_{join}>0 && (9)\\
&\Omega(S,i)=\lbrace (j,\Lambda,k):\ j,k\in U,\ j\ne k,\ \Lambda\subseteq U\setminus\lbrace j,k\rbrace ,\ (6),\ (9)\rbrace  && (10)\\
&F(S;i)=\min\left\lbrace \ \min_{k\in U}\Big[t_t^{ik}+F(S\cup\lbrace k\rbrace ;k)\Big],\ \ \min_{(j,\Lambda,k)\in\Omega(S,i)}\Big[B_{ij\Lambda k}+F\big(S\cup\lbrace j,k\rbrace \cup\Lambda;k\big)\Big]\right\rbrace  && (11)\\
&F(C;i)=t_t^{i0} && (12)\\
&T=F(\varnothing;0) && (13)
\end{aligned}
```

<a id="explanations"></a>
## 3. Explanation of each equation

- **(1)** Truck travel time: shortest-path length on the actual bidirectional OSM road graph divided by truck speed. Here $`a_i`$ is the road access point of node $`i`$ and $`G_{\mathrm{und}}`$ ignores one-way rules while retaining actual roads. Distances are in km, times in hours. Customer locations inside buildings and their road access points are stored separately; drone launch/rendezvous coordinates use the road access positions.
- **(2)** Drone travel time: Euclidean distance (straight flight) divided by drone speed.
- **(3)** Shortest truck route from $`i`$ to $`k`$ through all customers of $`X`$: all visiting orders are tried and the best is taken; for the empty set it is the direct drive.
- **(4)** Pure flight time of the drone $`i\to j\to k`$, without waiting.
- **(5)** Time from launch to meeting: the larger of the truck's route time through $`\Lambda`$ and the drone's flight time.
- **(6)** Endurance constraint: flight plus waiting does not exceed $`e_d`$. Since $`P(i,\Lambda,k)\le h\le e_d`$, the size of $`\Lambda`$ is naturally bounded.
- **(7)** Total duration of a drone move: preparation, time to meeting, recovery. This is $`T_{join}`$.
- **(8)** Time for the truck alone to serve customers $`\Lambda\cup\lbrace j\rbrace `$ on the segment $`i\to k`$ using the best visiting order.
- **(9)** Admissibility test: the drone is used only if it is faster than the truck alone for the same set of customers. This filter does not discard optimal solutions, because otherwise the same customers can be served by truck-only moves.
- **(10)** Set of admissible drone moves.
- **(11)** Main recursion: the first term is an ordinary truck move; the second is a drone move that serves $`j`$, all of $`\Lambda`$, and $`k`$, which are all added to $`S`$.
- **(12)** Terminal condition: when all customers are served, the truck returns to the depot.
- **(13)** Objective: minimum total time to serve all customers and return to the depot, starting from $`S=\varnothing`$, $`i=0`$.

## 4. Assumptions and remarks

- The rendezvous happens only at a customer node served by the truck; the drone cannot return directly to the depot, so the last customer is always served by the truck.
- The number of states grows exponentially (subsets $`\Lambda`$ and visiting orders in (3)), so the exact DP is suited to small instances (roughly 10–15 customers); constraint (6) cuts the search considerably.

---

## 5. Experiment settings

This file specifies only the student's simplified model, not the article algorithm. For each of 50 saved instances with 12 in-building customers, compare truck-only, this DP with $`p_d=r_d=1/60`$ hour (60 seconds each), this same DP with $`p_d=r_d=1/3600`$ hour (1 second each), and the separately implemented paper method. Reoptimise both DP settings with identical inputs apart from the two handling times. Truck-only disables drone moves. The road metric above replaces the previous Manhattan approximation to meet the real-map experiment requirement; the DP recurrence is retained.

The restriction against drone recovery at the depot and the endurance/waiting convention are retained from the existing student model, not inferred from the new task description. They must be reported as model assumptions rather than imposed on the paper method. The previously stated 10–15-customer range is an estimate, not a measured runtime guarantee.
