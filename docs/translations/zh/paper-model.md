# 飞行伙伴旅行商问题（FSTSP）：数学模型

[英文主文档](../../paper-model.md)的完整译文。

[自主 DP：全部 13 个方程](model.md) · [论文启发式与实现](paper-method.md) · [README](README.md)

来源：C. C. Murray, A. G. Chu，《The flying sidekick traveling salesman problem: Optimization of drone-assisted parcel delivery》，*Transportation Research Part C* 54 (2015)，86–109，第 3.2 节。


> **实验角色。** 本文对应必须实现的第四个对照方法，不能仅作为背景。学生简化 DP 独立实现。共用 50 组各 12 位客户、忽略单行规则的 OSM 道路时间矩阵、仓库和车辆共同参数。主要对照实验中，起飞准备与回收各为 60 秒；1 秒敏感性设置仅适用于学生 DP。这些是实验设置，并非声称论文原始默认值如此。
>
> **算法与数学表述。** 下列方程定义 MILP，并未给出论文启发式的具体实现。论文对照默认使用其卡车—无人机启发式。来源对应关系和明确的适配见 [paper-method.md](paper-method.md)。MILP 可单独用于小实例验证；必须标明实际方法和求解状态，不能把启发式结果称为已证明最优。论文与学生模型在会合或续航方面的差异必须明确保留。
>
> **来源核验。** 已对照本地 PDF 核验第 3.3 节算法 1–5，用于程序实现；见 [paper-method.md](paper-method.md)。下列 MILP 转录尚未完成逐项核验，程序未将其直接用作求解器输入。若实现 MILP，必须先核验索引、计时约定与大 M 上界。不能由本摘要推定存在电池质量或载荷相关能耗模型。

## 1. 问题描述

共有 $`c`$ 个客户，每个客户必须被服务且仅被服务一次，由驾驶员驾驶的送货卡车或与卡车协同作业的无人机（UAV）完成。若包裹过重、需要签收，或客户位置不适合无人机降落，则该客户只能由卡车服务。卡车和无人机均从同一个配送中心（仓库）出发并各返回一次；两者可以同行（无人机由卡车载运，从而节省电量），也可以独立行驶。

在一个配送周期内，无人机可执行多次"架次"（sortie），每个架次由三个节点组成：起飞节点、由无人机服务的客户、会合（回收）节点。架次可从仓库起飞，也可从客户点起飞（由司机装载包裹）；起飞前可能需要服务时间 $`s_L`$（更换电池、装载包裹）。架次终点可以是仓库或卡车所在位置；若在卡车处回收，可能需要回收时间 $`s_R`$。无人机每个架次的飞行时间不得超过续航时间 $`e`$。**目标：** 最小化服务所有客户并使两种车辆返回仓库所需的总时间。

### 假设

- 无人机每个架次只服务一个客户，但无人机在空中时卡车可服务多个客户。
- 无人机在架次中持续飞行，不能中途降落以节省电量或等待卡车。
- 若无人机在客户 $`i`$ 被回收，可从 $`i`$ 再次起飞；但若从 $`i`$ 起飞，则不能在 $`i`$ 返回卡车。
- 会合可以发生在由卡车服务的客户点或返回仓库；卡车不得为回收无人机而重复访问客户服务节点。
- 在抽象服务节点模型中，两种车辆除仓库外均不得访问非客户服务节点，也不得重复服务客户。把卡车弧展开为真实道路路径时，可以重复经过道路交叉口和路段；这不构成额外的客户访问。
- 若架次终点为仓库，则无人机退出服务（不能再从仓库起飞）。

## 2. 符号说明

**集合**

- $`C=\lbrace 1,\dots,c\rbrace `$：全部客户；$`C'\subseteq C`$：无人机可服务的客户。
- 仓库有两个编号：$`0`$（出发）和 $`c+1`$（返回）。$`N=\lbrace 0,1,\dots,c+1\rbrace `$。
- $`N_0=\lbrace 0,1,\dots,c\rbrace `$：车辆可出发的节点；$`N_+=\lbrace 1,\dots,c+1\rbrace `$：车辆可到达的节点。
- $`P`$：可行无人机架次 $`\langle i,j,k\rangle`$ 的集合，满足：(i) $`i\in N_0`$；(ii) $`j\in C'\setminus\lbrace i\rbrace `$；(iii) $`k\in N_+`$，$`k\ne i`$，$`k\ne j`$，且 $`s'_{ij}+s'_{jk}\le e`$。

**参数**

- $`s_{ij}`$：卡车从 $`i\in N_0`$ 到 $`j\in N_+`$ 的行驶时间（$`s_{ii}`$ 无定义）。
- $`s'_{ij}`$：无人机的飞行时间（允许 $`s'_{0,c+1}\ne 0`$，用于只有一个客户且由无人机从仓库直送的特殊情形）。
- $`s_L`$、$`s_R`$：无人机起飞准备时间、回收时间。
- $`e`$：无人机续航时间。
- $`M`$：足够大的常数，不小于两种车辆返回仓库的最晚时刻。可用最近邻卡车路线求上界：令 $`M=0`$，每次把到最近未访问客户 $`j`$ 的 $`s_{ij}`$ 累加到 $`M`$，最后加上返回仓库的时间。

**决策变量**

- $`x_{ij}\in\lbrace 0,1\rbrace `$：卡车从 $`i`$ 直接行驶到 $`j`$ 时为 1。
- $`y_{ijk}\in\lbrace 0,1\rbrace `$：无人机从 $`i`$ 起飞、服务客户 $`j`$、并在 $`k`$ 处返回卡车/仓库时为 1。
- $`t_j\ge 0`$，$`t'_j\ge 0`$：卡车 / 无人机到达节点 $`j`$ 的时间；$`t_0=t'_0=0`$。
- $`p_{ij}\in\lbrace 0,1\rbrace `$：在卡车路径上客户 $`i`$ 先于客户 $`j`$ 被访问时为 1（对仅由无人机服务的客户无意义）；$`p_{0j}=1`$。
- $`u_i`$，$`1\le u_i\le c+2`$：节点 $`i`$ 在卡车路径中的位置（用于消除子回路）。

<a id="equations"></a>
## 3. 混合整数线性规划模型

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
## 4. 各式含义

**目标函数与卡车路径**

- **(1)** 最小化卡车到达终点仓库的时间 $`t_{c+1}`$。约束 (14)–(15) 将其与无人机返回时间联系起来，因此该目标等价于 $`\min\max\lbrace t_{c+1},t'_{c+1}\rbrace `$。
- **(2)** 每个客户恰好被访问一次，由卡车或无人机完成。
- **(3)** 卡车从仓库出发恰好一次。
- **(4)** 卡车返回仓库恰好一次。
- **(5)** 卡车的子回路消除约束（MTZ 型）；$`u_i`$ 的取值范围由 (29) 给出。
- **(6)** 流量守恒：卡车进入客户 $`j`$，也必须从 $`j`$ 离开。

**无人机架次结构**

- **(7)** 无人机从任一节点（包括仓库）最多起飞一次。
- **(8)** 无人机在任一节点（包括终点仓库）最多被回收一次。
- **(9)** 若无人机从客户 $`i`$ 起飞并在 $`k`$ 被回收，则卡车必须同时访问 $`i`$ 和 $`k`$。
- **(10)** 若无人机从仓库起飞并在 $`k`$ 被回收，则卡车必须访问 $`k`$。
- **(11)** 若无人机从客户 $`i`$ 起飞并在 $`k`$ 被回收，则卡车先访问 $`i`$、后访问 $`k`$。

**时间同步**

- **(12)–(13)** 在起飞节点 $`i`$ 强制 $`t'_i=t_i`$：卡车与无人机同时到达该节点（二者可在不同时间离开仓库）。
- **(14)–(15)** 在回收节点 $`k`$ 强制 $`t'_k=t_k`$。
- **(16)** 卡车到达 $`k`$ 的时间：到达 $`h`$ 的时间 + 行驶时间 $`s_{hk}`$ + （若无人机从 $`k`$ 起飞）起飞时间 $`s_L`$ + （若无人机在 $`k`$ 被回收）回收时间 $`s_R`$。若卡车不走 $`h\to k`$，则该约束不起作用。
- **(17)** 若无人机从 $`i`$ 起飞，则其到达 $`j`$ 的时间包含飞行时间 $`s'_{ij}`$（此处不加 $`s_L`$，因为 (12)–(13) 强制 $`t'_i=t_i`$，而 $`s_L`$ 已包含在 (16) 中）。
- **(18)** 若无人机在 $`k`$ 被回收，其有效到达时间包含 $`j\to k`$ 的飞行时间与回收时间 $`s_R`$。若没有该式，(16) 可能在无人机实际到达之前就把回收时间计入卡车。例：卡车最早 9 时到达 $`k`$，无人机 11 时到达，$`s_R=1`$，则正确的同步时刻为 12。
- **(19)** 续航约束：从 $`i`$ 出发（即 $`t'_j-s'_{ij}`$）到到达 $`k`$ 的时间不得超过 $`e`$；仅当 $`y_{ijk}=1`$ 时起作用。

**顺序与架次一致性**

- **(20)–(21)** 通过卡车顺序变量 $`u`$ 定义 $`p_{ij}`$：当且仅当 $`u_i<u_j`$ 时 $`p_{ij}=1`$。
- **(22)** 任意两个客户中，必有一个先被访问。
- **(23)** 架次不得重叠：若从 $`i`$ 起飞的无人机在 $`k`$ 被回收，随后从 $`l`$ 起飞（$`p_{il}=1`$），则在 $`l`$ 的起飞时间不能早于在 $`k`$ 的返回时间。该式依赖 (26) 中的 $`p_{0l}=1`$。

**初始条件与变量定义域**

- **(24)–(25)** 两种车辆均在时刻 0 出发。
- **(26)** 仓库节点 0 先于所有客户。
- **(27)–(28)、(32)** $`x`$、$`y`$、$`p`$ 为二元变量。
- **(29)** 位置变量 $`u`$ 的上下界。
- **(30)–(31)** 到达时间非负。

## 5. 补充说明

该问题是 NP-hard（是 TSP 的推广）。作者指出，即便只有 10 个客户，MILP 求解器也可能需要数小时，因此提出了"先规划路线再重新分配"的启发式算法：先为卡车求解 TSP，然后在净节省时间为正时，迭代地把可由无人机服务的客户改派给无人机架次。
