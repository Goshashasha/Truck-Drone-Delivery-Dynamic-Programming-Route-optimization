# truck-drone-delivery-dp

这是 **SCUT（华南理工大学）2026 年秋季**的教学项目，面向完成类似优化作业的学生。Goshashasha 提出自主模型和实验设计；程序由人工智能依据该模型、说明和课程任务辅助生成。这是一种学习示例，并非课程官方答案，也不声称提出新的科研算法。

**语言：**[English — 主版本](../../../README.md) · [Русский](../ru/README.md) · 中文

**学习顺序：**[作业](../../assignment/project-guide.pdf) → [模型](model.md) → 下方离线小示例 → [架构](architecture.md) → [复现实验](experiments.md)。

作业要求有意义的决策、模型、适当方法、数值比较、敏感性或扩展，以及结果解释；明确不要求开发新算法。本项目研究客户分配、路线及操作时间敏感性，不优化电池容量或飞行速度。

项目研究无人机何时能够缩短城市配送时间。在相同客户集上比较纯卡车、自主精确动态规划和 Murray–Chu 启发式，并单独评估起飞与回收时间的影响。

**详细数学文档**

| 文档 | 内容 |
|---|---|
| [自主 DP 模型](model.md) | 完整问题定义、符号、方程 (1)–(13)、解释与假设 |
| [论文 FSTSP 数学模型](paper-model.md) | 完整 MILP 转录、符号、方程 (1)–(32) 及解释 |
| [论文启发式实现](paper-method.md) | 算法 1–5 对应关系及明确的实现改编 |

## 目录

- [配送问题](#problem)
- [论文方法与 FSTSP 模型](#article)
- [自主模型与方程](#dp)
- [experiment_03 路线比较](#examples)
- [程序运行逻辑](#code)
- [运行与输出](#run)

<a id="problem"></a>
## 1. 配送问题

卡车必须完成配送并返回仓库。道路绕行使一些地址的访问耗时较高。无人机可以直接飞往这些客户，卡车同时服务其他客户，随后在路线上的另一地点会合。

仅有飞行速度不能保证收益：起飞和回收需要时间，车辆可能互相等待，无人机续航也有限。因此需要联合决定访问顺序、服务方式和起飞/会合点。目标是最小化全部配送及返回仓库的完成时间。

项目使用真实 OpenStreetMap 道路和建筑。路网转为双向，忽略单行限制。这是实验简化，并非可直接使用的导航指令。

<a id="article"></a>
## 2. 论文方法与 FSTSP 模型

依据 C. C. Murray 与 A. G. Chu 的 *The Flying Sidekick Traveling Salesman Problem: Optimization of Drone-Assisted Parcel Delivery*（2015）。[作者提供的论文](https://www.chasemurray.com/wp-content/uploads/2016/04/The_Flying_Sidekick_TSP.pdf)介绍 FSTSP 及近似求解过程。本项目研究一辆卡车与一架随车无人机。

每位客户恰好由一种交通工具服务一次。无人机每架次携带一件包裹，卡车可同时服务多位客户。架次由起飞点、无人机客户和会合点组成。回收后才能执行下一架次。论文方法允许在最终仓库回收。

### MILP 方程概览

论文建立混合整数线性规划。设 $`C`$ 为客户，$`0`$ 与 $`n+1`$ 表示同一实际仓库的出发和返回。二元变量 $`x_{ik}`$ 选择卡车弧，$`y_{ijk}`$ 选择无人机架次。$`t_i,t'_i`$ 描述时间，$`u_i,p_{ik}`$ 描述访问顺序。

| 方程组 | 作用 |
|---|---|
| 目标 $`\min t_{n+1}`$ | 最小化完成时间 |
| $`\sum_i x_{ij}+\sum_{i,k}y_{ijk}=1`$，$`j\in C`$ | 在可行弧和架次上保证每客户恰好服务一次 |
| 出发、返回和流守恒 | 连接出发仓库与返回仓库的卡车路径 |
| $`u_i,p_{ik}`$ 顺序约束 | 排除子回路并协调起飞和会合顺序 |
| $`x`$ 与 $`y`$ 的联系 | 仅在卡车在场时允许起飞和回收 |
| 足够大 $`M`$ 的时间约束 | 激活选中弧和架次的行驶与同步 |
| 无人机续航 | 限制包括等待的持续时间 |
| 架次不重叠 | 禁止同一无人机同时执行任务 |

这是结构概览，不是完整可执行 MILP。[论文方法文档](paper-method.md)解释方程组和实现对应关系。[完整 MILP 转录、符号与方程解释](paper-model.md)单独公开，并保留尚未完整核验的说明。程序**不求解论文 MILP**。

### 已实现的启发式

`article` 场景实现第 3.3 节算法 1–5 的路线重分配启发式。先建立卡车 TSP 路线，再评估客户删除、重插和无人机分配，选择最大正改进，更新子路线并固定有效架次的边界。直到无改进或达到迭代上限。

本项目精确求解初始 TSP。每次修改还检查完整物理时间线、可行性和实际改进。因此它是可行性核验后的改编版本，不具有 FSTSP 最优性证明。[实现对应与改编](paper-method.md)另行说明。

联合区段的物理持续时间：

```math
B=s_L+\max(T_{truck},T_{flight})+s_R.
```

最大值表示先到者等待。论文实现采用 $`\max(T_{truck},T_{flight})+s_R\le e`$ 检查续航，起飞准备不计入续航。

<a id="dp"></a>
## 3. 自主模型与方程

自主简化模型用于小规模实例的精确联合决策和操作时间分析。DP 考察可行服务区段划分及其最优后续，而非仅进行连续局部改进。最优性仅在**自身假设范围内**成立。

### 共同输入和纯卡车模型

设 $`C=\lbrace 1,\ldots,n\rbrace `$、仓库为 $`0`$、道路接入点为 $`a_i`$、建筑内客户为 $`b_j`$。代码使用米和秒，将 km/h 转为 m/s：

```math
t^T_{ik}=d_G(a_i,a_k)/v_T,\qquad
 t^{out}_{ij}=\|a_i-b_j\|/v_D,\qquad
 t^{in}_{jk}=\|b_j-a_k\|/v_D.
```

卡车沿路网最短路径行驶，无人机沿起飞接入点到客户、再到会合接入点的直线飞行。额外客户服务时间为零。

`truck_only` 精确求解旅行商问题。$`H_i(A,k)`$ 为从 $`i`$ 出发，访问 $`A`$ 中所有客户并结束于 $`k\in A`$ 的最短时间：

```math
H_i(\lbrace k\rbrace ,k)=t^T_{ik},
```
```math
H_i(A,k)=\min_{q\in A\setminus\lbrace k\rbrace }\big[H_i(A\setminus\lbrace k\rbrace ,q)+t^T_{qk}\big],
```
```math
T_{truck}=\min_{k\in C}\big[H_0(C,k)+t^T_{k0}\big].
```

前两式为 Held–Karp 子集递推，最后一式返回仓库闭合路线。联合 DP 复用相同路径表。

### 联合配送方程

$`S`$ 是已服务客户，$`U=C\setminus S`$ 是剩余客户，$`i`$ 是当前卡车与无人机共同位置。经过 $`\Lambda`$、结束于 $`k`$ 的最佳卡车路径为：

```math
P(i,\Lambda,k)=H_i(\Lambda\cup\lbrace k\rbrace ,k),\qquad P(i,\varnothing,k)=t^T_{ik}.
```

对于服务 $`j`$ 并在另一客户 $`k`$ 处会合的架次：

```math
f_{ijk}=t^{out}_{ij}+t^{in}_{jk},\qquad
h_{ij\Lambda k}=\max\lbrace P(i,\Lambda,k),f_{ijk}\rbrace ,
```
```math
h_{ij\Lambda k}\le e,\qquad
B_{ij\Lambda k}=s_L+h_{ij\Lambda k}+s_R.
```

$`f`$ 为飞行时间，$`h`$ 为会合前运动与等待，$`B`$ 为完整联合动作时间。自主模型续航限制 $`h`$，不包含起飞和回收。

仅在正节省时考虑无人机区段：

```math
P(i,\Lambda\cup\lbrace j\rbrace ,k)-B_{ij\Lambda k}>0.
```

比较保持客户集合和端点一致。不划算的联合区段可由纯卡车替代，因此此筛选保留本模型最优性。

设 $`\Omega(S,i)`$ 包含可行 $`(j,\Lambda,k)`$，其中 $`j,k\in U`$、$`j\ne k`$、$`\Lambda\subseteq U\setminus\lbrace j,k\rbrace `$。最短剩余时间满足：

```math
F(S;i)=\min\left\lbrace
\begin{aligned}
&\min_{k\in U}\left[t^T_{ik}+F(S\cup\lbrace k\rbrace ;k)\right],\\
&\min_{(j,\Lambda,k)\in\Omega(S,i)}\left[B_{ij\Lambda k}+F(S\cup\lbrace j,k\rbrace \cup\Lambda;k)\right]
\end{aligned}
\right\rbrace .
```

第一项由卡车服务一位客户并携带无人机；第二项由无人机服务 $`j`$，卡车并行服务 $`\Lambda`$ 与 $`k`$。终止条件和结果：

```math
F(C;i)=t^T_{i0},\qquad T=F(\varnothing;0).
```

[详细模型](model.md)提供更多方程解释。

### 比较范围

自主 DP 仅允许在尚未服务的卡车客户处会合，禁止仓库回收，因此最后一位客户由卡车服务。论文实现允许最终仓库回收，并将回收时间计入续航。实验所有客户均适用无人机；不单独建模包裹质量和能耗。

结果差异包含搜索过程与可行域两方面。DP 的 `optimal` 状态不证明原 FSTSP 最优。子集枚举呈指数增长，适用于小规模实例。

<a id="examples"></a>
## 4. experiment_03 路线比较

保存的[实验](../../../results/experiment_03)有 50 组、每组 12 位客户，共 200 个可行解。区域为赫尔辛基中心 2 × 2 km 方形，路网缓冲 750 m，seed 42。卡车/无人机速度为 30/50 km/h，续航 1800 秒。标准起飞与回收各 60 秒，快速场景各 1 秒。同实例的四种场景使用相同输入。

参数来源：60 秒操作依据论文第 5.1 节。30/50 km/h 是项目设置，并非论文以 mph 给出的原速度。论文实验中出现 30 分钟续航，但本项目并不复现其原实例设计。1 秒是敏感性场景；尚未研究其他参数敏感性。

### 总体结果

| 场景 | 平均完成时间，分钟 | 中位数，分钟 |
|---|---:|---:|
| 纯卡车 | 18.163 | 17.934 |
| 标准 DP | 17.388 | 17.107 |
| 快速操作 DP | 10.838 | 10.980 |
| 论文启发式 | 17.695 | 17.405 |

来源：[summary.json](../../../results/experiment_03/summary.json)。快速操作配对平均节省 393.01 秒。这是参数敏感性，不是相同条件下的算法比较。标准 DP 在 27 个案例优于改编启发式、23 个相同（容差 1e-6 秒）；可行域不同，不能将差值解释为 FSTSP 最优间隙。

![配送完成时间分布](../../../results/experiment_03/plots/delivery_time.png)

### 阅读路线比较

下列为全部 50 个实例中 `article − simple_dp` 差值最大的三例。编号与数据中从零开始的 `instance_id` 相同。时间为秒，括号内为无人机客户数。

| 实例 | 纯卡车 | DP | 快速 DP | 论文启发式 | 论文 − DP |
|---|---:|---:|---:|---:|---:|
| 26 | 1285.20 (0) | 1079.36 (3) | 725.36 (3) | 1225.13 (2) | 145.77 |
| 31 | 1036.99 (0) | 946.60 (2) | 650.71 (5) | 1036.99 (0) | 90.39 |
| 8 | 1103.76 (0) | 1020.72 (2) | 658.77 (4) | 1103.76 (0) | 83.04 |

来源：[results.csv](../../../results/experiment_03/results.csv)。完整路线与时间线在 [solutions](../../../results/experiment_03/solutions)。

四个面板使用相同地理和客户：**左上纯卡车，右上标准 DP，左下快速 DP，右下论文启发式**。蓝实线是卡车道路路径，绿虚线是无人机架次，黄色星号为仓库，红方块为客户。架次连接卡车起飞点、无人机客户和后续会合点。图片展示最终路线，不是搜索中间迭代。地图标题采用从 1 开始的 027、032、009，分别对应 ID 26、31、8。

### 实例 26：联合优化多个区段

![实例 26 的四种路线](../../images/experiment_03/026_comparison.png)

标准 DP 相对纯卡车节省 16.02%，启发式节省 4.67%。[DP 解](../../../results/experiment_03/solutions/026_simple_dp.json)包含：

| 步骤 | 卡车路径 | 并行无人机架次 |
|---|---|---|
| 1 | `0 → 3 → 11 → 5` | `0 → 4 → 5` |
| 2 | `5 → 12` | `5 → 9 → 12` |
| 3 | `12 → 10 → 7 → 8 → 6 → 2` | `12 → 1 → 2` |
| 4 | `2 → 0` | 无人机随车 |

第一步卡车服务 3、11 并到 5 会合，无人机服务 4。三个架次说明需要同时选择无人机客户和卡车客户子集。比较右侧两个面板可见 DP 与启发式的分配不同。

全尺寸：[卡车](../../images/experiment_03/026_truck_only.png)、[DP](../../images/experiment_03/026_simple_dp.png)、[快速 DP](../../images/experiment_03/026_simple_dp_fast.png)、[启发式](../../images/experiment_03/026_article.png)。

### 实例 31：局部启发式未发现改进

![实例 31 的四种路线](../../images/experiment_03/031_comparison.png)

[论文启发式](../../../results/experiment_03/solutions/031_article.json)保留初始 TSP 时间且无无人机架次。[标准 DP](../../../results/experiment_03/solutions/031_simple_dp.json)找到两个架次，节省 8.72%。快速操作时最优架次数增至五次，相对纯卡车节省 37.25%。左下面板说明操作时间改变的是配送计划本身，而不仅是固定路线的持续时间。

全尺寸：[卡车](../../images/experiment_03/031_truck_only.png)、[DP](../../images/experiment_03/031_simple_dp.png)、[快速 DP](../../images/experiment_03/031_simple_dp_fast.png)、[启发式](../../images/experiment_03/031_article.png)。

### 实例 8：操作成本限制无人机使用

![实例 8 的四种路线](../../images/experiment_03/008_comparison.png)

启发式仍保留初始纯卡车路线。标准 DP 节省 7.52%，快速 DP 节省 40.32%；无人机客户从两位增至四位。比较右上与左下可见，降低操作成本使更多联合动作变得划算。这些案例反映局部搜索在该数据上的限制，并不证明 DP 对所有 FSTSP 变体更优。

全尺寸：[卡车](../../images/experiment_03/008_truck_only.png)、[DP](../../images/experiment_03/008_simple_dp.png)、[快速 DP](../../images/experiment_03/008_simple_dp_fast.png)、[启发式](../../images/experiment_03/008_article.png)。

附加文档图片由保存的解绘制，未重新优化或更改实验输入。在根目录运行 `python -m tools.render_readme_routes` 即可复现。原[路线目录](../../../results/experiment_03/routes)有前五个实例，`instance_001` 对应 ID 0。

<a id="code"></a>
## 5. 程序运行逻辑

1. **配置。**[config.json](../../../config.json)规定区域、实例数、种子、车辆、操作与样式；[config.py](../../../delivery/config.py)加载并验证。
2. **地理。**[geo.py](../../../delivery/geo.py)从网络、缓存或文件载入 OSM，投影到米制，建立双向图，在建筑内抽样客户。客户和道路接入位置分开存储，再构建时间矩阵。
3. **保存输入。**[experiment.py](../../../delivery/experiment.py)保存地图、实例、有效配置和指纹，保证共享输入并防止混用不兼容实验。
4. **精确求解。**[simple_dp.py](../../../delivery/solvers/simple_dp.py)中的 `RouteTable` 计算 Held–Karp 和基准 TSP，`StudentDP` 计算联合区段和递推。集合用位掩码表示，Numba 编译循环。两个操作场景共享表但分别重新优化；回溯恢复路径和无人机分配。
5. **启发式。**[article.py](../../../delivery/solvers/article.py)从同一 TSP 独立执行论文路线重分配，返回 `heuristic` 或 `iteration_limit`。
6. **验证。**[validation.py](../../../delivery/validation.py)独立重放时间、客户服务和续航；`--resume` 也重新检查保存的解。
7. **报告。**[plots.py](../../../delivery/plots.py)绘制地图和箱线图。实验保存单独解、汇总表及统计。JIT 预热不计入求解时间，共享预处理单列为 `shared_preprocessing_s`。

百分比节省：

```math
100\,(T_{truck}-T_{scenario})/T_{truck}.
```

正值表示配送时间减少。求解运行时间与配送时间不同，计算成本比较还需考虑预处理。

<a id="run"></a>
## 6. 运行与输出

使用本地验证过的 **Python 3.12**。包声明 Python ≥3.12，但其他版本未经本地验证。所有命令从仓库根目录运行。

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

Linux/macOS：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

若无法激活 PowerShell 环境，将 `python` 替换为 `.\.venv\Scripts\python.exe`。安装后的 `truck-drone` 等同于 `python -m delivery`，`run_experiment.py` 保留兼容用途。

先运行五客户离线合成示例：

```bash
python -m delivery demo --runs 1 --customers 5 --output results/my_demo
```

它运行并验证四种场景，保存路线和结果表。地图为合成数据，不是赫尔辛基。首次运行包含 Numba 编译。

只读审计发布的实验：

```bash
python -m tools.verify_results results/experiment_03 --read-only
python -m unittest discover -s tests -v
python -m tools.check_docs
```

新实验修改 `config.json` 并指定新目录：

```bash
python -m delivery run --config config.json --output results/my_experiment
python -m delivery run --config config.json --output results/my_experiment --resume
python -m tools.render_readme_routes
```

`--resume` 验证并复用保存的解，不重新计算。默认输出 `results/osm` 是历史本地批次，显式 `--output` 可避免冲突。首次 OSM 下载需要网络，`map.osm_file` 支持本地地图。新下载可能变化，不保证复现固定快照。

将保存输入离线重算到新目录的方法见[实验说明](experiments.md)。其他参数可修改，但未纳入发布的敏感性实验。仅 `experiment_03` 计划纳入 Git，其他本地结果目录保留且被忽略。

| 输出 | 内容 |
|---|---|
| `effective_config.json`、`manifest.json` | 实际设置与来源 |
| `map.json`、`instances/` | 地图和可复现客户集 |
| `solutions/` | 路线、分配、状态与时间线 |
| `results.csv`、`results.json` | 配送时间、节省与计算成本 |
| `summary.json` | 均值、中位数、四分位数和敏感性 |
| `routes/`、`plots/` | 路线和汇总图 |
| `run_status.json`、`plot_errors.json` | 完成情况与绘图错误 |

精确子集 DP 呈指数增长，配置最多允许 15 位客户，不保证运行时间。模型假设速度恒定、额外服务时间为零、所有包裹可用无人机。不建模载重、天气、禁飞区、电池能耗与质量。结论仅适用于该区域和这些生成实例。

原创代码与文档：[MIT](../../../LICENSE)，© 2026 Goshashasha。OSM 数据和课程 PDF 保留各自条款，见[第三方声明](THIRD_PARTY_NOTICES.md)。地图：© OpenStreetMap contributors。

欢迎通过 issues 或 pull requests 提问和提出修改。报告错误时请提供命令、配置及出现的问题；修改代码后请运行上文介绍的测试。

**AI 使用：**实现由 AI 根据作者模型、说明和任务辅助生成；仓库准备和文档也使用了 ChatGPT/Codex。学生仍须理解并核验复用的工作。
