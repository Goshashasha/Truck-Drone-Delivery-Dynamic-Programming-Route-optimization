# English

## Mapping the implementation to the paper

Source: the local PDF *The Flying Sidekick Traveling Salesman Problem: Optimization of Drone-Assisted Parcel Delivery*, Murray & Chu (2015), Section 3.3, printed pages 94–97 (PDF pages 9–12). Algorithms 1–5 were checked, rather than relying only on the previous MILP transcription. Author's version: https://www.chasemurray.com/wp-content/uploads/2016/04/The_Flying_Sidekick_TSP.pdf .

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

---

# 中文

## 实现与论文的对应关系

来源：本地 PDF *The Flying Sidekick Traveling Salesman Problem: Optimization of Drone-Assisted Parcel Delivery*，Murray 与 Chu（2015），第 3.3 节，印刷页 94–97（PDF 第 9–12 页）。已核验算法 1–5，而非仅依赖先前转录的 MILP。作者版本：https://www.chasemurray.com/wp-content/uploads/2016/04/The_Flying_Sidekick_TSP.pdf 。

第四个情景是 FSTSP，而不是第 4 节的 PDSTSP。这是启发式方法，不声称结果最优。下列实现决定在编写求解器之前已明确记录。

| 来源 | `delivery/solvers/article.py` 中的实现 |
|---|---|
| 算法 1：初始 TSP、Cprime、遍历客户与子路线、选择最佳正改进 | `solve_article`：初始精确 TSP、候选集合、全局选择最高评分 |
| 算法 2：受现有无人机等待限制的删除节省量 | `removal_saving` |
| 算法 3：将卡车客户移入已有无人机任务的子路线 | 遍历相邻节点并检查新的时序与持续时间 |
| 算法 4：在空闲子路线中起飞与回收 | 遍历所有有序端点对，计入起飞、等待与回收成本 |
| 算法 5：更新路线、子路线与时间；从 Cprime 移除起飞点、回收点和无人机客户 | `apply_drone`：删除客户、划分空闲子路线并固定边界 |

共同实验适配：

- 所有方法共用一张实际双向 OSM 道路网，替代论文测试实例的曼哈顿度量。这是地理输入适配，不是新启发式。
- 假定全部 12 件包裹均可由无人机配送；实际质量、签收要求和降落适宜性未知。不虚构电池质量或能耗方程。保存的实例含 `drone_eligible` 字段，论文方法遵守该字段。
- 初始 TSP 用 Held–Karp 精确求解。论文允许不同的 `solveTSP` 实现；此子步骤不要求 MILP。
- 出发仓库与返回仓库是同一物理地点的不同逻辑节点。序列化时，最终子路线中的返回仓库记为 0。无人机可在该仓库回收，但返仓后不得再次起飞。
- 仓库和客户处的操作时长相同，由实验设定。起飞准备与回收阻塞卡车。道路接驳处服务的额外时长为零；这是假设，不是建筑内包裹交付速度的实测值。
- 共用物理段计算为 `launch + max(truck, flight) + recovery`。论文方法的续航限制作用于 `max(truck, flight) + recovery`，学生 DP 则作用于 `max(truck, flight)`。两种方法中，无人机等待都消耗续航。论文约定在有效返回时间中计入 `s_R`（公式 18–19）；初始起飞准备不消耗飞行续航。
- 算法 2 的有效时间统一到起飞准备结束时刻。删除客户后，`t_prime[b] - (t[a] + flight + recovery)` 化为 `truck_after_removal - flight`。保留保守评分 `min(detour_saving, truck_after_removal - flight)`，即使它为负，也不改为完整局部优化。
- 算法 3 中，同一子路线内部的迁移在删除客户后评估；同时检查原始保守持续时间条件，并加上插入成本。既有无人机架次边界固定。
- 对每个候选修改额外重算完整物理时间线，并检查全部架次。拒绝不可行或实际上未缩短完成时间的修改。这一明确的保护层可能在边界情况下产生不同于字面伪代码的结果；结果标记为 `Murray–Chu route-and-reassign, feasibility-checked adaptation`。
- 达到可配置迭代上限时，返回状态为 `iteration_limit` 的可行解，而不是“最优”或“完全收敛”。按客户与子路线编号顺序确定性地处理相同评分。

该结果不是论文 MILP 的求解结果，也不声称逐位复现作者代码。原始模型的可行集合可能不同；图表比较的是明确列出的假设下所得的时间。
