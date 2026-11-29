# English

## Technical specification

#### 1. Goal and model references

Implement a Python experiment on one real city area to decide which customers are served by truck and which by drone. The student's own simplified model, based on lecture material and solved by dynamic programming, is specified in `Simple_truck_drone_dp_model_en_ch.md`. The paper supplies a separate comparison algorithm, described in `FSTSP_article_model_en_ch.md`. Implementing the paper method is required; it is not background only. Do not replace the student's model with the paper's model or call both methods DP.

#### 2. Experimental design

Download OpenStreetMap roads and building footprints around a configurable centre coordinate. Keep one map and one depot fixed. Generate **50 random instances of 12 customers inside buildings**. Run all four scenarios on exactly the same data for each instance:

| ID | Method | Launch time per sortie | Recovery time per sortie |
|---|---|---|---|
| `truck_only` | Exact truck-only tour | Not applicable | Not applicable |
| `simple_dp` | Student's simplified truck + drone DP | 60 seconds | 60 seconds |
| `simple_dp_fast` | Same DP, reoptimised | 1 second | 1 second |
| `article` | Independently implemented paper algorithm | 60 seconds | 60 seconds |

The article's handling times are a common experimental setting, not a claim about original paper defaults. Record adaptations from the source. Sensitivity analysis changes both launch and recovery from 60 to 1 second; all other DP inputs stay fixed. Reoptimise assignments and routes rather than subtracting time from the original solution. No intermediate parameter sweep is required. The batch contains 200 attempted scenario runs.

#### 3. Geography and instance generation

1. Configure centre latitude/longitude, area size, road download buffer and depot. Previously suggested Helsinki coordinates and sizes are examples only. Use a metric projection appropriate to the selected city.
2. Cache roads and building polygons, recording OSM identifiers, extent and projection. Download surrounding roads so shortest paths can leave the customer placement area.
3. Restrict truck travel to actual drivable road edges. Treat edges as bidirectional to ignore one-way rules while retaining connectivity, lengths and road geometry. Use road shortest paths, never Manhattan distance or straight-line truck shortcuts. Retain edge sequences for maps.
4. Explicit sampling assumption: sample 12 usable building footprints uniformly without replacement, then sample one point inside each footprint. Exclude invalid or unreachable buildings. Fail clearly if fewer than 12 usable buildings exist; do not fall back to random points anywhere in the square.
5. Store each in-building customer location separately from its road access point. Prefer mapped entrance/access connections, otherwise document a nearest-road projection. The truck hands over at road access; it does not drive inside buildings. Use the same access/service convention across methods and record any added service duration. Drone flights use customer coordinates and road-access positions of launch/rendezvous nodes.
6. Keep the depot fixed at its configured position, defaulting to road access nearest the map centre. Depot and customer access points must belong to one connected road component. Drone distances use straight lines in metric coordinates.
7. Generate and save all 50 instances once with reproducible seeds before solving. Reuse coordinates, depot, matrices and common parameters for all four scenarios. Document and fix any article-specific eligibility data per instance.

#### 4. Configuration and architecture

Use a separate configuration file (the implementation uses `config.json`). Required defaults: `n_runs=50`, `n_customers=12`, normal launch/recovery `60/60` seconds, fast launch/recovery `1/1` seconds. Both fast values may be set to zero for a zero-overhead scenario. Internally use seconds and metres with explicit speed conversions; convert at the boundary when implementing formulas in hours/km. One second is 1/3600 hour.

Expose map settings, depot, seed, vehicle speeds, endurance, cache/output paths, article algorithm settings and solver time limits. Speeds and endurance are configurable documented assumptions or sourced values, not numbers fixed by this task. Do not invent battery-mass or payload-energy equations.

Suggested modules: `config`, `geo`, `instances`, `travel_times`, `solvers/truck_only`, `solvers/simple_dp`, `solvers/article`, `experiments`, `plots`, `cli`. Solvers receive instance data and never download maps or regenerate clients.

#### 5. Solvers

- Truck-only: exact TSP on the common road-time matrix including return to the depot; subset DP is appropriate for 12 customers.
- Both student scenarios: implement the student's recurrence and feasibility rules, with route reconstruction; only the two handling times change. The drone is carried during ordinary truck moves. Preserve the model's rendezvous restriction and report differences from the paper.
- Article: default to the paper's truck-drone heuristic as the comparison algorithm. Before coding, specify all phases and map them to source sections in the PDF. The paper's MILP is a separate formulation and can optionally validate small instances; solving only the MILP is not reproducing the heuristic. Never relabel the student's DP as the article method. Record status, runtime and applicable optimality gap; heuristic results are not proven optimal.
- Reconstruct truck order and road paths, drone sorties, waiting/handling times and the vehicle assigned to every customer. Validate each solution under its own model. An exact solution of a simplified model does not prove equal physical accuracy or equivalence to the paper.

#### 6. Metrics and required outputs

Delivery time is elapsed modelled time from the common start until all customers are served and both vehicles return to the depot. Include driving, flight, waiting/synchronisation, launch, recovery and any explicit service time. Exclude Python execution, downloading and plotting; record solver runtime separately. Do not sum simultaneous truck and drone travel as sequential activity.

After collecting results, produce two required **box plots**:

1. Absolute delivery time in minutes: four scenario groups, 50 observations each for a fully successful batch.
2. Percentage time saved relative to truck-only on the same instance: `100 * (T[r,truck_only] - T[r,s]) / T[r,truck_only]`. Positive means faster delivery; negative means slower delivery. Show the three comparison groups and a zero reference line; an optional truck-only group is identically zero. Use all 50 instances and compute paired percentages before summarising, not the ratio of group means.

Save CSV/JSON with instance ID, seed, scenario, completion time, percentage time saved, solver runtime/status, assignments, sorties and effective parameters. Save all 200 solutions and use all 50 instances in both box plots. Save instances and map cache. Save four route maps only for the first five instances in separate `routes/instance_NNN/` folders (20 maps). Configure this with `experiment.route_maps=first` and `experiment.route_map_limit=5`. Draw truck routes as blue solid lines, drone flights as green dashed lines, the physical depot at the generation centre as a large yellow star, and customers as red squares. All experiment and style parameters belong in the separate config. Report valid counts, mean, median, quartiles and paired differences between the two DP settings. Retain unsuccessful statuses and disclose missing observations; never fabricate values or silently discard unsuccessful runs.

#### 7. Validation and acceptance

Verify 50 saved instances with 12 in-building customers, a shared map/depot and four attempted scenarios per instance. Check road-only routes, reverse traversal of a one-way road, connected access points and unit conversions. Replay solutions to check exactly-once service, endurance, synchronisation and depot return under each model. Validate TSP and DP with small hand cases, and validate the article implementation separately against the source. Exact DP must satisfy `T_simple_dp_fast <= T_simple_dp <= T_truck_only` within tolerance. No ranking between DP and the article is guaranteed. Provide reproducible inputs, both required box plots and a README with dependency setup and one batch command. Measure runtime rather than promising an unverified completion time.

---

# 中文

## 技术规格说明书

#### 1. 目标与模型引用

在同一真实城市区域内实现 Python 实验，确定哪些客户由卡车服务、哪些由无人机服务。学生根据课堂知识自主建立并采用动态规划求解的简化模型见 `Simple_truck_drone_dp_model_en_ch.md`。论文提供独立对照算法，见 `FSTSP_article_model_en_ch.md`。论文方法是必须实现的内容，不仅作为背景。不得以论文模型替代学生模型，也不得把两者均称为 DP。

#### 2. 实验设计

围绕可配置的中心坐标下载 OpenStreetMap 道路与建筑轮廓，整个实验固定同一地图和仓库。生成 **50 组随机实例，每组 12 位建筑内客户**。每组在完全相同的数据上运行四种情景：

| ID | 方法 | 每架次起飞准备时间 | 每架次回收时间 |
|---|---|---|---|
| `truck_only` | 精确的仅卡车巡回路线 | 不适用 | 不适用 |
| `simple_dp` | 学生简化卡车与无人机 DP | 60 秒 | 60 秒 |
| `simple_dp_fast` | 同一 DP，重新优化 | 1 秒 | 1 秒 |
| `article` | 独立实现的论文算法 | 60 秒 | 60 秒 |

论文情景的操作时间是统一实验设置，并非声称论文原始默认值如此。记录对原文的适配。敏感性分析同时把起飞准备与回收各从 60 秒改为 1 秒，其余 DP 输入保持不变。重新优化分工与路线，不能直接从旧解中减去时间。不要求扫描中间参数值。整批共尝试 200 次情景求解。

#### 3. 地理数据与实例生成

1. 配置中心纬度/经度、区域大小、道路下载缓冲区和仓库。先前建议的赫尔辛基坐标与范围仅为示例。使用适合选定城市的米制投影。
2. 缓存道路与建筑多边形，并记录 OSM 标识、范围与投影。下载周边道路，允许最短路径离开客户抽样区域。
3. 卡车只能沿真实可行驶道路边行进。把边视为双向以忽略单行规则，同时保留连通性、长度和道路几何。必须使用道路最短路径，禁止曼哈顿距离或卡车直线捷径。保存道路边序列供绘图使用。
4. 明确抽样假设：在可用建筑轮廓中等概率不放回抽取 12 栋，再分别在每栋内部随机抽取一个点。排除无效或不可达建筑。若可用建筑不足 12 栋则明确报错，不能改为在整个正方形内任意撒点。
5. 分别保存建筑内客户坐标与道路接驳点。优先使用已绘制的入口/接驳连接，否则明确记录最近道路投影的约定。卡车在道路接驳处交付，不在建筑内部行驶。各方法使用相同接驳/服务约定，并记录新增服务时间。无人机使用客户坐标及起飞/会合节点的道路接驳位置。
6. 仓库位置固定为配置位置，默认采用地图中心附近的道路接驳点。仓库和客户接驳点必须位于同一连通分量。无人机距离采用米制坐标中的直线距离。
7. 求解前，使用可复现种子一次生成并保存全部 50 组实例。四种情景共用坐标、仓库、矩阵和共同参数。记录并固定每组实例中论文方法特有的客户资格数据。

#### 4. 配置与架构

采用独立配置文件，当前实现使用 `config.json`。所需默认值为 `n_runs=50`、`n_customers=12`，普通起飞准备/回收为 `60/60` 秒，快速起飞准备/回收为 `1/1` 秒。若要完全忽略操作开销，可将两项快速值都设置为零。内部统一使用秒与米，显式进行速度换算；实现以小时/公里为单位的公式时，在求解器边界转换。1 秒为 1/3600 小时。

开放地图设置、仓库、种子、车辆速度、续航、缓存/输出路径、论文算法设置和求解器时限。速度与续航应为可配置且明确记录的假设或有来源的值，而非任务固定数值。不得虚构电池质量或载荷能耗方程。

建议模块包括 `config`、`geo`、`instances`、`travel_times`、`solvers/truck_only`、`solvers/simple_dp`、`solvers/article`、`experiments`、`plots` 和 `cli`。求解器接收实例数据，不得下载地图或重新生成客户。

#### 5. 求解器

- 仅卡车：在共同道路时间矩阵上精确求解 TSP，含返回仓库；12 位客户适合使用子集 DP。
- 两种学生情景：实现学生的递推与可行性规则并恢复路线，仅改变两项操作时间。普通卡车移动时无人机随车携带。保留模型的会合限制，并报告与论文的差异。
- 论文：默认采用原文卡车—无人机启发式作为对照。编码前明确各阶段，并对应 PDF 来源章节。论文 MILP 是独立数学表述，可选用于小实例验证；只求解 MILP 不等于复现启发式。不能把学生 DP 改标签称作论文方法。记录状态、运行时间及适用时的最优性差距，不能声称启发式结果已证明最优。
- 恢复卡车访问顺序与道路路径、无人机架次、等待/操作时间和逐客户车辆分工。按各模型规则验证各解。简化模型的精确解不证明其物理精度与论文相同，也不证明两模型等价。

#### 6. 指标与必需输出

配送时间是从共同开始时刻到全部客户完成服务、两种车辆均返仓的模型经过时间。包括行驶、飞行、等待/同步、起飞准备、回收及明确建模的服务时间。排除 Python 执行、下载与绘图；求解器运行时间另记。卡车与无人机同时行进时，不得按串行活动直接相加。

收集结果后生成两张必需的**箱线图**：

1. 绝对配送时间，以分钟计：四个情景组；完整成功批次每组 50 个观测值。
2. 同一实例相对仅卡车基准的时间节省百分比：`100 * (T[r,truck_only] - T[r,s]) / T[r,truck_only]`。正值表示更快，负值表示更慢。显示三个对照组及零参考线；可选的仅卡车组恒为零。使用全部 50 组，先逐实例配对计算百分比，再汇总，不能采用组均值之比。

保存 CSV/JSON，包含实例 ID、种子、情景、完成时间、时间节省百分比、求解器运行时间/状态、客户分工、无人机架次和实际参数。保存全部 200 个解，两张箱线图均使用全部 50 组实例。保存实例与地图缓存。仅为前五组分别在 `routes/instance_NNN/` 目录保存四张路线图，共 20 张，由 `experiment.route_maps=first` 和 `experiment.route_map_limit=5` 配置。卡车路线为蓝色实线，无人机飞行为绿色虚线，生成中心的物理仓库为大黄色星形，客户为红色方块。全部实验与样式参数均置于独立配置。报告有效数量、均值、中位数、四分位数及两种 DP 设置的配对差异。保留未成功状态并披露缺失观测，不得伪造数值或静默删除失败运行。

#### 7. 验证与验收

验证已保存的 50 组实例各有 12 位建筑内客户、共享地图与仓库、每组尝试四种情景。检查道路内行驶、反向通过单行道路、接驳点连通性与单位换算。重放各解，检查每位客户恰好服务一次、续航、同步及各模型规则下的返仓。小型手算实例验证 TSP 与 DP，并单独对照来源验证论文实现。允许数值误差时，精确 DP 必须满足 `T_simple_dp_fast <= T_simple_dp <= T_truck_only`，但不保证 DP 与论文方法的优劣顺序。提供可复现输入、两张规定箱线图，以及含依赖安装和单条批量运行命令的 README。运行时间应实测，不能作未经验证的保证。
