# English

## Truck–Drone Delivery Model (simplified FSTSP, DP)

#### 1. Model description

The student's own simplified truck-and-drone delivery model, developed using lecture material after studying Murray & Chu (2015), and solved by dynamic programming over subsets. It is distinct from the paper's formulation and algorithm. The truck and the drone start at the depot (node 0). At each step the truck, standing at node $i$, makes one of two moves:

1. Drives to customer $k$ with the drone carried on the truck (no drone sortie).
2. Launches the drone $i\to j\to k$ (serving customer $j$) while the truck itself drives from $i$ to $k$ through an arbitrary subset $\Lambda$ of unserved customers (possibly empty) and serves customer $k$ at the rendezvous point.

The duration of a drone move is preparation time + time until the meeting + recovery time, where the time until the meeting is the larger of the truck time and the drone time (whoever arrives first waits). Drone endurance bounds the flight including waiting. A drone move is considered only if it is faster than the truck serving the same set of customers alone ($\mathrm{diff}>0$). Customer weight is not modelled: every customer may be served by the drone.

**Notation**

- $C$: customers; $N=\{0,1,\dots,m\}$: all nodes; $S$: served customers; $U=C\setminus S$: unserved customers.
- $p_d$, $r_d$: drone preparation (launch) time and recovery time [h].
- $v_d$, $v_t$: drone and truck speeds [km/h]; $e_d$: drone endurance [h].
- $(x_i,y_i)$: coordinates of node $i$.
- $P(i,X,k)$: travel time of the shortest truck route from $i$ to $k$ visiting all customers of set $X$.

#### 2. System of equations

$$
\begin{aligned}
&l_{ij}=d_{G_{\mathrm{und}}}(a_i,a_j), \qquad t_t^{ij}=\frac{l_{ij}}{v_t} && (1)\\
&L_d^{ij}=\sqrt{(x_i-x_j)^2+(y_i-y_j)^2}, \qquad t_d^{ij}=\frac{L_d^{ij}}{v_d} && (2)\\
&P(i,X,k)=\min_{\sigma\in\mathrm{Perm}(X)}\Big[t_t^{i\sigma_1}+\sum_{s=1}^{|X|-1}t_t^{\sigma_s\sigma_{s+1}}+t_t^{\sigma_{|X|}k}\Big],\quad P(i,\varnothing,k)=t_t^{ik} && (3)\\
&f_{ijk}=t_d^{ij}+t_d^{jk} && (4)\\
&h_{ij\Lambda k}=\max\big(P(i,\Lambda,k),\ f_{ijk}\big) && (5)\\
&h_{ij\Lambda k}\le e_d && (6)\\
&B_{ij\Lambda k}=p_d+h_{ij\Lambda k}+r_d \;=\; T_{join} && (7)\\
&T_{truck}=P\big(i,\Lambda\cup\{j\},k\big) && (8)\\
&\mathrm{diff}=T_{truck}-T_{join}>0 && (9)\\
&\Omega(S,i)=\{(j,\Lambda,k):\ j,k\in U,\ j\ne k,\ \Lambda\subseteq U\setminus\{j,k\},\ (6),\ (9)\} && (10)\\
&F(S;i)=\min\left\{\ \min_{k\in U}\Big[t_t^{ik}+F(S\cup\{k\};k)\Big],\ \ \min_{(j,\Lambda,k)\in\Omega(S,i)}\Big[B_{ij\Lambda k}+F\big(S\cup\{j,k\}\cup\Lambda;k\big)\Big]\right\} && (11)\\
&F(C;i)=t_t^{i0} && (12)\\
&T=F(\varnothing;0) && (13)
\end{aligned}
$$

#### 3. Explanation of each equation

- **(1)** Truck travel time: shortest-path length on the actual bidirectional OSM road graph divided by truck speed. Here $a_i$ is the road access point of node $i$ and $G_{\mathrm{und}}$ ignores one-way rules while retaining actual roads. Distances are in km, times in hours. Customer locations inside buildings and their road access points are stored separately; drone launch/rendezvous coordinates use the road access positions.
- **(2)** Drone travel time: Euclidean distance (straight flight) divided by drone speed.
- **(3)** Shortest truck route from $i$ to $k$ through all customers of $X$: all visiting orders are tried and the best is taken; for the empty set it is the direct drive.
- **(4)** Pure flight time of the drone $i\to j\to k$, without waiting.
- **(5)** Time from launch to meeting: the larger of the truck's route time through $\Lambda$ and the drone's flight time.
- **(6)** Endurance constraint: flight plus waiting does not exceed $e_d$. Since $P(i,\Lambda,k)\le h\le e_d$, the size of $\Lambda$ is naturally bounded.
- **(7)** Total duration of a drone move: preparation, time to meeting, recovery. This is $T_{join}$.
- **(8)** Time for the truck alone to serve customers $\Lambda\cup\{j\}$ on the segment $i\to k$ using the best visiting order.
- **(9)** Admissibility test: the drone is used only if it is faster than the truck alone for the same set of customers. This filter does not discard optimal solutions, because otherwise the same customers can be served by truck-only moves.
- **(10)** Set of admissible drone moves.
- **(11)** Main recursion: the first term is an ordinary truck move; the second is a drone move that serves $j$, all of $\Lambda$, and $k$, which are all added to $S$.
- **(12)** Terminal condition: when all customers are served, the truck returns to the depot.
- **(13)** Objective: minimum total time to serve all customers and return to the depot, starting from $S=\varnothing$, $i=0$.

#### 4. Assumptions and remarks

- The rendezvous happens only at a customer node served by the truck; the drone cannot return directly to the depot, so the last customer is always served by the truck.
- The number of states grows exponentially (subsets $\Lambda$ and visiting orders in (3)), so the exact DP is suited to small instances (roughly 10–15 customers); constraint (6) cuts the search considerably.

---

#### 5. Experiment settings

This file specifies only the student's simplified model, not the article algorithm. For each of 50 saved instances with 12 in-building customers, compare truck-only, this DP with $p_d=r_d=1/60$ hour (60 seconds each), this same DP with $p_d=r_d=1/3600$ hour (1 second each), and the separately implemented paper method. Reoptimise both DP settings with identical inputs apart from the two handling times. Truck-only disables drone moves. The road metric above replaces the previous Manhattan approximation to meet the real-map experiment requirement; the DP recurrence is retained.

The restriction against drone recovery at the depot and the endurance/waiting convention are retained from the existing student model, not inferred from the new task description. They must be reported as model assumptions rather than imposed on the paper method. The previously stated 10–15-customer range is an estimate, not a measured runtime guarantee.

---

# 中文

## 卡车—无人机配送模型（简化 FSTSP，动态规划）

#### 1. 模型描述

这是学生阅读 Murray & Chu (2015) 后，根据课堂知识建立的自主简化模型，采用子集动态规划求解，与论文模型及算法分开实现。卡车和无人机从配送中心（节点 0）出发。在每一步中，位于节点 $i$ 的卡车执行以下两种动作之一：

1. 携带无人机直接开往客户 $k$，本次不执行无人机架次。
2. 放飞无人机 $i\to j\to k$（由无人机服务客户 $j$），同时卡车自己从 $i$ 开往 $k$，途中服务任意数量（可为零）的未服务客户子集 $\Lambda$，并在会合点服务客户 $k$。

无人机动作的耗时 = 准备时间 + 到会合点的时间 + 回收时间，其中到会合点的时间取卡车用时与无人机用时中的较大者（先到的一方等待）。无人机续航限制包括等待在内的整个飞行时间。仅当无人机动作比卡车单独服务同一批客户更快（$\mathrm{diff}>0$）时才予以考虑。模型不考虑包裹重量：任一客户都可由无人机服务。

**符号说明**

- $C$：客户集合；$N=\{0,1,\dots,m\}$：全部节点；$S$：已服务客户；$U=C\setminus S$：未服务客户。
- $p_d$、$r_d$：无人机准备（起飞）时间与回收时间 [h]。
- $v_d$、$v_t$：无人机与卡车速度 [km/h]；$e_d$：无人机续航时间 [h]。
- $(x_i,y_i)$：节点 $i$ 的坐标。
- $P(i,X,k)$：卡车从 $i$ 到 $k$、且访问集合 $X$ 中所有客户的最短行驶时间。

#### 2. 方程组

$$
\begin{aligned}
&l_{ij}=d_{G_{\mathrm{und}}}(a_i,a_j), \qquad t_t^{ij}=\frac{l_{ij}}{v_t} && (1)\\
&L_d^{ij}=\sqrt{(x_i-x_j)^2+(y_i-y_j)^2}, \qquad t_d^{ij}=\frac{L_d^{ij}}{v_d} && (2)\\
&P(i,X,k)=\min_{\sigma\in\mathrm{Perm}(X)}\Big[t_t^{i\sigma_1}+\sum_{s=1}^{|X|-1}t_t^{\sigma_s\sigma_{s+1}}+t_t^{\sigma_{|X|}k}\Big],\quad P(i,\varnothing,k)=t_t^{ik} && (3)\\
&f_{ijk}=t_d^{ij}+t_d^{jk} && (4)\\
&h_{ij\Lambda k}=\max\big(P(i,\Lambda,k),\ f_{ijk}\big) && (5)\\
&h_{ij\Lambda k}\le e_d && (6)\\
&B_{ij\Lambda k}=p_d+h_{ij\Lambda k}+r_d \;=\; T_{join} && (7)\\
&T_{truck}=P\big(i,\Lambda\cup\{j\},k\big) && (8)\\
&\mathrm{diff}=T_{truck}-T_{join}>0 && (9)\\
&\Omega(S,i)=\{(j,\Lambda,k):\ j,k\in U,\ j\ne k,\ \Lambda\subseteq U\setminus\{j,k\},\ (6),\ (9)\} && (10)\\
&F(S;i)=\min\left\{\ \min_{k\in U}\Big[t_t^{ik}+F(S\cup\{k\};k)\Big],\ \ \min_{(j,\Lambda,k)\in\Omega(S,i)}\Big[B_{ij\Lambda k}+F\big(S\cup\{j,k\}\cup\Lambda;k\big)\Big]\right\} && (11)\\
&F(C;i)=t_t^{i0} && (12)\\
&T=F(\varnothing;0) && (13)
\end{aligned}
$$

#### 3. 各式含义

- **(1)** 卡车行驶时间：实际 OSM 双向道路图上接驳点之间的最短路径长度除以卡车速度；忽略单行规则但保留真实道路。$a_i$ 为道路接驳点。距离单位为公里，时间单位为小时。建筑内客户位置和道路接驳点分别存储；无人机起飞与会合使用道路接驳位置。
- **(2)** 无人机飞行时间：欧氏距离（直线飞行）除以无人机速度。
- **(3)** 卡车从 $i$ 经过 $X$ 中所有客户到 $k$ 的最短路线：遍历所有访问顺序取最优；集合为空时即直接行驶。
- **(4)** 无人机 $i\to j\to k$ 的纯飞行时间，不含等待。
- **(5)** 从起飞到会合的时间：卡车经 $\Lambda$ 的路线用时与无人机飞行用时中的较大者。
- **(6)** 续航约束：飞行加等待的时间不超过 $e_d$。由于 $P(i,\Lambda,k)\le h\le e_d$，$\Lambda$ 的规模自然受到限制。
- **(7)** 无人机动作的总耗时：准备、到会合点、回收，即 $T_{join}$。
- **(8)** 卡车单独在 $i\to k$ 段服务客户 $\Lambda\cup\{j\}$ 所需时间（取最优访问顺序）。
- **(9)** 可行性判断：仅当无人机比卡车单独服务同一批客户更快时才使用。该过滤不会丢失最优解，因为否则这些客户可由卡车单独的动作完成。
- **(10)** 允许的无人机动作集合。
- **(11)** 主递推式：第一项为普通卡车行驶；第二项为无人机动作，服务 $j$、$\Lambda$ 中全部客户和 $k$，并把它们都加入 $S$。
- **(12)** 终止条件：所有客户服务完毕后，卡车返回配送中心。
- **(13)** 目标函数：从 $S=\varnothing$、$i=0$ 开始，服务所有客户并返回配送中心的最短总时间。

#### 4. 假设与说明

- 会合只能发生在由卡车服务的客户节点；无人机不能直接返回配送中心，因此最后一个客户总是由卡车服务。
- 状态数随子集 $\Lambda$ 和 (3) 中的访问顺序呈指数增长，因此精确动态规划适用于小规模算例（约 10–15 个客户）；约束 (6) 能显著缩小搜索空间。

#### 5. 实验设置

本文件仅定义学生自主建立的简化模型，不定义论文算法。对保存的 50 组实例（每组 12 位建筑内客户）分别运行：仅卡车、起飞准备与回收时间各为 $p_d=r_d=1/60$ 小时（各 60 秒）的本 DP、同一 DP 但各为 $p_d=r_d=1/3600$ 小时（各 1 秒），以及独立实现的论文方法。除这两项操作时间外，两种 DP 的输入保持一致，并分别重新优化。仅卡车情景关闭无人机动作。为满足真实地图实验要求，上文道路最短路径度量替代了先前的曼哈顿近似；DP 递推不变。

禁止无人机在仓库回收的限制，以及续航与等待时间的约定，均保留自已有学生模型，并非从新任务描述推断而来。应将其报告为模型假设，不能直接施加于论文方法。先前所述约 10–15 位客户的规模只是估计，不是经过测量的运行时间保证。
