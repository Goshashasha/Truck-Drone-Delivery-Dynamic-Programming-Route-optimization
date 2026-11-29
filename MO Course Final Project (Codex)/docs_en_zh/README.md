# English

## Delivery experiment: truck and drone

The program implements 50 random instances of 12 customers on one map and four scenarios: truck only, the student's exact DP, the same DP with faster launch/recovery, and an independent Murray–Chu (2015) heuristic. Customers are inside OSM buildings; the truck uses actual roads in both directions.

### Running on Windows / PowerShell

The local `.venv` environment has already been created. From the project directory:

```powershell
.\.venv\Scripts\python.exe -m delivery run --config config.json
```

The first run requires internet access and an available public Overpass server. Later downloads use the cache. The supplied centre settings are **an example for Helsinki**, not your final chosen study area. Change `map.center_lat`, `map.center_lon` and `map.size_m` first if you need another area.

If Overpass is unavailable, the program tries the official OSM map API for small areas. For offline use, save a `.osm` XML export or Overpass JSON containing roads and buildings for the area and set its path in `map.osm_file`. It must cover the sampling square and road buffer. Network errors never silently replace a real map with synthetic data.

To recreate the environment:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

In environments with `PIP_NO_INDEX=1`, enable the package index to install from PyPI:

```powershell
$env:PIP_NO_INDEX = '0'
.\.venv\Scripts\python.exe -m pip install -r requirements.txt --index-url https://pypi.org/simple
```

### Implementation stages

1. `delivery/config.py`, `config.json`: parameters and unit validation.
2. `delivery/geo.py`: OSM, buildings, metric projection, bidirectional road graph, 50 saved instances and travel-time matrices.
3. `delivery/solvers/simple_dp.py`: exact TSP and the student's DP. Held–Karp computes subset road routes; expensive tables are reused across both DP settings. Vehicle assignments are reconstructed from the solution.
4. `delivery/solvers/article.py`: independent implementation of Algorithms 1–5 from Section 3.3 of the paper. Source mapping and adaptations are listed in [ARTICLE_IMPLEMENTATION.md](ARTICLE_IMPLEMENTATION.md).
5. `delivery/validation.py`: independent replay of each solution's timeline and feasibility.
6. `delivery/experiment.py`, `delivery/plots.py`: 200 calculations, all solutions, 20 maps for the first five instances, paired percentages and box plots.

Prepare and save the map/customers without running solvers:

```powershell
.\.venv\Scripts\python.exe -m delivery prepare --config config.json
```

Run the experiment or resume an interrupted calculation:

```powershell
.\.venv\Scripts\python.exe -m delivery run --config config.json
.\.venv\Scripts\python.exe -m delivery run --config config.json --resume
```

`--resume` revalidates saved solutions. Changed parameters require a new output directory so different experiments are not mixed:

```powershell
.\.venv\Scripts\python.exe -m delivery run --config config.json --output results/experiment_02
```

Test without internet, **using a clearly labelled synthetic map**:

```powershell
.\.venv\Scripts\python.exe -m delivery demo
.\.venv\Scripts\python.exe -m delivery demo --runs 50 --output results/my_demo_50
```

By default, the demo contains three instances of 12 customers. It checks the program, but does not provide scientific results for the chosen city area. `results/validation_50` is a completed 50 × 12 validation run containing 200 solutions, 200 maps and two plots.

### Configuration

All adjustable experiment and styling parameters are in [config.json](../config.json). Units are metres, seconds and km/h. Changing `fast_launch_s` / `fast_recovery_s` requires no code changes.

| Section / field | Purpose |
|---|---|
| `map.center_lat`, `center_lon` | Map centre and physical depot |
| `map.size_m` | Side length of the square from which buildings are sampled |
| `map.road_buffer_m` | Additional road area for detours |
| `map.max_access_distance_m` | Maximum accepted building-to-road access distance |
| `map.cache_dir` | Cache of original OSM data |
| `map.osm_file` | `null` for network loading; path to local `.osm` XML or Overpass JSON for offline loading |
| `map.osm_api_url` | Fallback official OSM map API for small areas; `null` disables it |
| `map.overpass_urls` | Public mirrors tried in sequence |
| `map.http_method` | GET or POST for Overpass |
| `map.user_agent` | Application identification for the public server |
| `map.connect_timeout_s`, `request_timeout_s`, `query_timeout_s` | Network timeouts and Overpass query limit |
| `experiment.n_runs`, `n_customers`, `seed` | Number of instances, customer count and reproducible seed |
| `experiment.output_dir` | Main output directory |
| `experiment.route_maps` | `first`: maps for the first N instances (default); `all`: all maps; `none`: no maps |
| `experiment.route_map_limit` | N for `first`, default 5: 20 maps while retaining 50 × 4 solutions |
| `vehicles.truck_speed_kmh`, `drone_speed_kmh`, `endurance_s` | Speeds and drone endurance; defaults are assumptions |
| `handling.launch_s`, `recovery_s` | Normal operations, 60 seconds each |
| `handling.fast_launch_s`, `fast_recovery_s` | Fast operations, currently **1 second each**; set **0 and 0** to remove them completely |
| `article.max_iterations` | Heuristic iteration limit; reaching it is recorded with a separate status |
| `depot` | `null`: depot at the map centre; explicit `[latitude, longitude]` must match the centre as required by the task |
| `plots.routes_dir` | Separate map folder, default `routes` inside the output directory |
| `plots.format`, `dpi`, `figure_width`, `figure_height` | PNG / SVG / PDF, resolution and figure size |
| `plots.truck_*` | Blue solid truck line and its width |
| `plots.drone_*` | Green dashed drone line and its width |
| `plots.depot_*` | Large yellow star and its size |
| `plots.customer_*` | Red squares and their size |
| `plots.road_*`, `building_color`, `access_color` | Road/building backgrounds and road-access connectors |
| `plots.show_customer_labels`, `show_access_connectors` | Customer numbering and road-access indicators |

Buildings are sampled uniformly without replacement; one point is sampled uniformly by building area, excluding courtyards. Building eligibility is checked beforehand: the distance from its representative point to a connected road plus its bounding-box diagonal must fit within the access threshold. This conservative filter may exclude large or remote buildings. If fewer than 12 eligible buildings remain, the program reports an error instead of placing arbitrary customers.

With `depot: null`, the depot star is exactly at the centre. The truck starts at the depot's nearest-road projection. Thin grey dotted connectors show that connection and customers' road access; they are not roads the truck can drive along. Handover at the access point has zero additional duration; the courier's walk from the road into the building is not modelled. The drone flies to the actual customer point inside the building. This is a geometric abstraction, not a check of physical landing feasibility.

### Saved outputs

```text
results/osm/
  effective_config.json       effective parameters
  manifest.json               source, map hash, package versions, seed
  map.json                    roads/buildings for offline reproduction
  instances/000.json ...      50 immutable input instances
  solutions/000_*.json ...    time, moves, assignments and timeline
  results.csv                200 rows: time, paired percentages, status
  results.json               the same results in JSON
  summary.json               means, medians, quartiles, sensitivity
  run_status.json             completion and error counts
  plot_errors.json            map export errors, if any
  routes/
    instance_001/
      truck_only.png
      simple_dp.png
      simple_dp_fast.png
      article.png
    ... instance_005/
  plots/
    delivery_time.png
    percentage_change.png
```

For each of the first five instances, save four maps with the same customer positions: 20 images total. Save solutions for all 50 instances and four scenarios: 200 solutions; both box plots use all 50 observations per scenario. The truck is a blue solid line, the drone a green dashed line, the depot a large yellow star, and customers red squares. Figure numbers match JSON customer IDs. If a solver does not select the drone, its map has no green lines.

Redraw results without solving again, including after changing styling in `config.json`:

```powershell
.\.venv\Scripts\python.exe -m delivery plot --output results/osm --config config.json
```

`plot --config` reads the `plots` section and map-count settings `experiment.route_maps` / `route_map_limit` from the supplied file. Saved physical parameters remain in force. Obsolete images outside the limit are removed; solutions remain. CSV/JSON percentages are recalculated from absolute times, so repeated calls do not flip signs again.

### Time, percentages and comparison limits

Delivery time includes travel, parallel operation, waiting, launch and recovery, and excludes downloading, Python computation and drawing. One coordinated segment takes `launch + max(truck, drone) + recovery`. `solver_runtime_s` is computation time, not delivery time. Shared table preprocessing and initial JIT compilation are recorded separately; do not sum shared preprocessing across the four scenarios as if these were independent costs.

Compute percentage time reduction for each paired instance as `100 * (T_truck_only - T_scenario) / T_truck_only`. For example, 80 minutes instead of 100 means a 20% time reduction. Positive means faster delivery, zero means no benefit, and negative means slower delivery; negative results are not hidden with an absolute value. CSV/JSON column `percentage_change` uses the same formula. The first box plot has four groups of time in minutes; the second has three groups of percentage time reduction and a zero reference line. Both use all 50 instances. Actual sample counts are shown when errors occur; statuses remain in the table.

DP is exact **within the student's simplified model**, not for every rule of the original paper. In particular, it forbids drone recovery at the depot; waiting consumes endurance, while launch/recovery operations do not enter that endurance limit. The article convention also includes recovery in endurance and permits a final drone return to the depot. All parcels are drone-eligible by default; actual masses and energy data are unknown. Differences are listed in `ARTICLE_IMPLEMENTATION.md`. Vehicle speeds are constant; congestion and turning restrictions are not modelled. The map is limited by the downloaded buffer: enlarge it if a route runs into the boundary.

### Validation

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m tools.verify_results results/osm
```

All 17 tests pass: TSP versus exhaustive enumeration, DP versus an independent literal recurrence, waiting and endurance, article-method depot recovery, UAV-ineligible parcels, bidirectional roads, multiple access points splitting one road edge, sampling outside polygon holes, OSM XML import, reproducibility, limiting maps to the first five instances, and repeatable percentage time-reduction calculations.

`results/validation_50` uses a synthetic map. A real `results/osm` batch was also completed: 50 instances of 12 customers, 200 feasible solutions and two box plots on the Helsinki map around `(60.1699, 24.9384)`; after changing the setting, 20 maps for the first five instances were retained. The area has 1587 buildings, of which 1545 pass the conservative access filter. Mean times under the supplied configuration are 18.16 min for truck only, 17.39 for DP, 10.84 for DP with 1-second operations, and 17.69 for the article heuristic. These are results for one area and its assumptions, not a universal assessment of the models.

`tools.verify_results` rechecks saved buildings, road geometry for every path, travel-time matrices, timelines, customer service, percentages and map-file integrity; it saves the report in `validation.json`.

---

# 中文

## 配送实验：卡车与无人机

程序在同一地图上生成 50 组随机实例，每组 12 位客户，并运行四种情景：仅卡车、学生的精确 DP、同一 DP 但采用更快的起飞准备与回收，以及独立的 Murray–Chu（2015）启发式。客户位于 OSM 建筑内；卡车沿真实道路双向行驶。

### 在 Windows / PowerShell 中运行

本地 `.venv` 环境已经建立。在项目目录执行：

```powershell
.\.venv\Scripts\python.exe -m delivery run --config config.json
```

首次运行需要联网且公共 Overpass 服务器可用，后续下载使用缓存。所提供配置中的中心坐标只是**赫尔辛基示例**，不是您最终选定的研究区域。如需其他区域，先修改 `map.center_lat`、`map.center_lon` 和 `map.size_m`。

Overpass 不可用时，程序尝试适用于小区域的官方 OSM map API。离线使用时，保存含所需道路和建筑的 `.osm` XML 导出文件或 Overpass JSON，并在 `map.osm_file` 中设置路径。文件应覆盖抽样正方形和道路缓冲区。网络错误不会导致程序悄悄用合成地图替代真实地图。

如需重新建立环境：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

环境变量为 `PIP_NO_INDEX=1` 时，需启用软件包索引才能从 PyPI 安装：

```powershell
$env:PIP_NO_INDEX = '0'
.\.venv\Scripts\python.exe -m pip install -r requirements.txt --index-url https://pypi.org/simple
```

### 分阶段实现

1. `delivery/config.py`、`config.json`：参数与单位校验。
2. `delivery/geo.py`：OSM、建筑、米制投影、双向道路图、50 组保存的实例和行驶时间矩阵。
3. `delivery/solvers/simple_dp.py`：精确 TSP 与学生 DP。Held–Karp 计算客户子集的道路路线；两种 DP 设置复用计算量大的表格。根据解恢复车辆分工。
4. `delivery/solvers/article.py`：独立实现论文第 3.3 节算法 1–5。来源对应关系与适配见 [ARTICLE_IMPLEMENTATION.md](ARTICLE_IMPLEMENTATION.md)。
5. `delivery/validation.py`：独立重算每个解的时间线与可行性。
6. `delivery/experiment.py`、`delivery/plots.py`：200 次计算、全部解、前五组的 20 张地图、配对百分比和箱线图。

仅准备并保存地图与客户，不运行求解器：

```powershell
.\.venv\Scripts\python.exe -m delivery prepare --config config.json
```

运行实验或继续中断的计算：

```powershell
.\.venv\Scripts\python.exe -m delivery run --config config.json
.\.venv\Scripts\python.exe -m delivery run --config config.json --resume
```

`--resume` 会重新验证已保存的解。修改参数后，应使用新结果目录，避免混合不同实验：

```powershell
.\.venv\Scripts\python.exe -m delivery run --config config.json --output results/experiment_02
```

无需联网的测试，**使用明确标注的合成地图**：

```powershell
.\.venv\Scripts\python.exe -m delivery demo
.\.venv\Scripts\python.exe -m delivery demo --runs 50 --output results/my_demo_50
```

演示默认含三组实例，每组 12 位客户。它检查程序是否工作，但不能作为选定城市区域的科学实验结果。`results/validation_50` 是已完成的 50 × 12 验证运行，含 200 个解、200 张地图和两张图表。

### 配置

全部可调整的实验与绘图参数位于 [config.json](../config.json)。单位为米、秒，速度单位为公里/小时。修改 `fast_launch_s` / `fast_recovery_s` 无需改代码。

| 部分 / 字段 | 用途 |
|---|---|
| `map.center_lat`、`center_lon` | 地图中心与物理仓库位置 |
| `map.size_m` | 选择建筑的正方形边长 |
| `map.road_buffer_m` | 为绕行额外下载的道路区域 |
| `map.max_access_distance_m` | 接受的建筑至道路接驳最大距离 |
| `map.cache_dir` | 原始 OSM 数据缓存 |
| `map.osm_file` | `null` 表示联网加载；离线加载时为本地 `.osm` XML 或 Overpass JSON 路径 |
| `map.osm_api_url` | 小区域的官方 OSM map API 备用端点；`null` 关闭 |
| `map.overpass_urls` | 按顺序尝试的公共镜像 |
| `map.http_method` | Overpass 的 GET 或 POST 方法 |
| `map.user_agent` | 向公共服务器提供的程序标识 |
| `map.connect_timeout_s`、`request_timeout_s`、`query_timeout_s` | 网络超时与 Overpass 查询时限 |
| `experiment.n_runs`、`n_customers`、`seed` | 实例数、客户数和可复现种子 |
| `experiment.output_dir` | 主结果目录 |
| `experiment.route_maps` | `first`：前 N 组地图（默认）；`all`：全部地图；`none`：不绘图 |
| `experiment.route_map_limit` | `first` 模式的 N，默认 5：保留 50 × 4 个解，仅绘制 20 张地图 |
| `vehicles.truck_speed_kmh`、`drone_speed_kmh`、`endurance_s` | 速度与无人机续航；默认值是假设 |
| `handling.launch_s`、`recovery_s` | 普通操作，各 60 秒 |
| `handling.fast_launch_s`、`fast_recovery_s` | 快速操作，目前**各 1 秒**；完全取消时设置为 **0 和 0** |
| `article.max_iterations` | 启发式迭代上限；达到上限以单独状态记录 |
| `depot` | `null`：仓库在地图中心；显式 `[纬度, 经度]` 按任务要求必须与中心一致 |
| `plots.routes_dir` | 独立路线图目录，默认为结果目录中的 `routes` |
| `plots.format`、`dpi`、`figure_width`、`figure_height` | PNG / SVG / PDF、分辨率与图片尺寸 |
| `plots.truck_*` | 蓝色实线及其宽度 |
| `plots.drone_*` | 绿色虚线及其宽度 |
| `plots.depot_*` | 大黄色星形及其大小 |
| `plots.customer_*` | 红色方块及其大小 |
| `plots.road_*`、`building_color`、`access_color` | 道路与建筑背景、道路接驳连接线 |
| `plots.show_customer_labels`、`show_access_connectors` | 客户编号和道路接驳标记 |

建筑等概率不放回抽样，每栋按面积均匀抽取一个点，并排除内庭。事先检查建筑资格：建筑代表点至连通道路的距离，加上外包矩形的对角线长度，应不超过接驳阈值。这是保守过滤，可能排除大型或偏远建筑。若剩余合格建筑不足 12 栋，程序报错，不会任意放置客户。

`depot: null` 时，仓库星形精确位于中心。卡车从仓库在最近道路上的投影点出发。细灰色点线表示该连接及客户的道路接驳连接，它们不是卡车可以行驶的道路。接驳点交付的额外时长为零，未建模快递员从道路步行进入建筑的时间。无人机飞往建筑内客户的原始位置。这是几何抽象，并非对实际降落可行性的验证。

### 保存的输出

```text
results/osm/
  effective_config.json       实际使用的参数
  manifest.json               来源、地图哈希、软件包版本、种子
  map.json                    用于离线复现的道路与建筑
  instances/000.json ...      50 组固定输入实例
  solutions/000_*.json ...    时间、动作、分工与时间线
  results.csv                200 行：时间、配对百分比、状态
  results.json               同一结果的 JSON 版本
  summary.json               均值、中位数、四分位数、敏感性
  run_status.json             完成情况与错误数量
  plot_errors.json            地图导出错误（如有）
  routes/
    instance_001/
      truck_only.png
      simple_dp.png
      simple_dp_fast.png
      article.png
    ... instance_005/
  plots/
    delivery_time.png
    percentage_change.png
```

前五组各保存四张客户位置相同的地图，共 20 张。全部 50 组、四种情景的解均保存，共 200 个；两张箱线图每种情景均使用 50 个观测值。卡车为蓝色实线，无人机为绿色虚线，仓库为大黄色星形，客户为红色方块。图上编号与 JSON 中的客户 ID 对应。算法未选择无人机时，该地图没有绿色线条。

无需重新求解即可重绘，包括修改 `config.json` 的样式后：

```powershell
.\.venv\Scripts\python.exe -m delivery plot --output results/osm --config config.json
```

`plot --config` 从指定文件读取 `plots` 部分及地图数量设置 `experiment.route_maps` / `route_map_limit`，物理参数仍使用已保存值。超出数量上限的旧图片会删除，解仍保留。CSV/JSON 百分比从绝对时间重算，因此重复调用不会再次翻转符号。

### 时间、百分比与比较限制

配送时间包括行程、并行作业、等待、起飞准备与回收，不包括下载、Python 计算和绘图。一个协作段用时为 `launch + max(truck, drone) + recovery`。`solver_runtime_s` 是计算时间，而非配送时间。共同表格预处理与初始 JIT 编译单独记录；不能把四种情景的共同预处理列相加，当作彼此独立的成本。

逐实例配对计算时间缩短百分比：`100 * (T_truck_only - T_scenario) / T_truck_only`。例如从 100 分钟降为 80 分钟，表示时间缩短 20%。正值表示加快，零表示无收益，负值表示变慢，不会用绝对值掩盖负结果。CSV/JSON 的 `percentage_change` 列采用同一公式。第一张箱线图有四组时间（分钟），第二张有三组时间缩短百分比及零基线，两者都使用全部 50 组实例。有错误时显示实际样本数，状态仍保留在结果表中。

DP **仅在学生自己的简化模型内精确**，不涵盖论文全部规则。具体而言，它禁止无人机在仓库回收；等待消耗续航，起飞准备与回收操作不计入该续航约束。论文约定还将回收计入续航，并允许无人机最终返仓。默认全部包裹适于无人机配送，真实质量与能耗数据未知。差异见 `ARTICLE_IMPLEMENTATION.md`。车辆速度恒定，未建模拥堵与转向限制。地图受已下载缓冲区约束；路线接近边界时应扩大缓冲区。

### 验证

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m tools.verify_results results/osm
```

全部 17 项测试通过：TSP 与穷举对照、DP 与独立字面递推对照、等待与续航、论文方法的仓库回收、不适于无人机的包裹、双向道路、多个接驳点分割同一道路边、建筑孔洞外抽样、OSM XML 导入、可复现性、仅绘制前五组地图，以及可重复的时间缩短百分比计算。

`results/validation_50` 使用合成地图。此外已完成真实 `results/osm` 批次：在 `(60.1699, 24.9384)` 附近的赫尔辛基地图上，50 组各 12 位客户、200 个可行解和两张箱线图；修改设置后保留前五组的 20 张地图。区域内有 1587 栋建筑，1545 栋通过保守接驳过滤。使用所提供配置时，平均时间为：仅卡车 18.16 分钟、DP 17.39 分钟、操作各 1 秒的 DP 10.84 分钟、论文启发式 17.69 分钟。这是特定区域与假设下的结果，不是对模型的普遍评价。

`tools.verify_results` 重新检查保存的建筑、所有路径的道路几何、行驶时间矩阵、时间线、客户服务、百分比及地图文件完整性，并将报告保存为 `validation.json`。
