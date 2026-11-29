"""Create English-first / Chinese-second copies of the five project Markdown files.

Run from the project root: python -m tools.create_bilingual_docs
Original documents, formulas, commands and program settings are preserved.
Once originals have been localized into Russian, retain and validate the existing
bilingual copies; translating later source edits requires a translation review.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs_en_zh"


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8-sig")


def nested_headings(text: str) -> str:
    """Keep language headings at level one; leave fenced examples unchanged."""
    result, fenced = [], False
    for line in text.strip().splitlines():
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and re.match(r"#{1,5} ", line):
            line = "#" + line
        result.append(line)
    return "\n".join(result)


def write(name: str, en: str, zh: str) -> None:
    # Links between copied Markdown files remain local; config lives one level above.
    en = en.replace("](config.json)", "](../config.json)")
    zh = zh.replace("](config.json)", "](../config.json)")
    output = "# English\n\n" + nested_headings(en) + "\n\n---\n\n# 中文\n\n" + nested_headings(zh) + "\n"
    (OUTPUT / name).write_text(output, encoding="utf-8")


def model_copies() -> None:
    name = "Simple_truck_drone_dp_model_en_ch.md"
    source = read(name)
    body, appendix = source.split("## Experiment settings / 实验设置", 1)
    en, zh = body.split("## 中文", 1)
    en = "# Truck–Drone Delivery Model (simplified FSTSP, DP)\n\n" + en.split("## English", 1)[1].strip()
    appendix_en = appendix.split("本文件仅定义", 1)[0].strip()
    en += "\n\n### 5. Experiment settings\n\n" + appendix_en
    zh = "# 卡车—无人机配送模型（简化 FSTSP，动态规划）\n\n" + zh.strip()
    zh = zh.replace("$a_i$ 为道路接驳点。", "$a_i$ 为道路接驳点。距离单位为公里，时间单位为小时。")
    zh += r'''

### 5. 实验设置

本文件仅定义学生自主建立的简化模型，不定义论文算法。对保存的 50 组实例（每组 12 位建筑内客户）分别运行：仅卡车、起飞准备与回收时间各为 $p_d=r_d=1/60$ 小时（各 60 秒）的本 DP、同一 DP 但各为 $p_d=r_d=1/3600$ 小时（各 1 秒），以及独立实现的论文方法。除这两项操作时间外，两种 DP 的输入保持一致，并分别重新优化。仅卡车情景关闭无人机动作。为满足真实地图实验要求，上文道路最短路径度量替代了先前的曼哈顿近似；DP 递推不变。

禁止无人机在仓库回收的限制，以及续航与等待时间的约定，均保留自已有学生模型，并非从新任务描述推断而来。应将其报告为模型假设，不能直接施加于论文方法。先前所述约 10–15 位客户的规模只是估计，不是经过测量的运行时间保证。
'''
    write(name, en.rstrip().removesuffix("---").rstrip(), zh)

    name = "FSTSP_article_model_en_ch.md"
    en, zh = read(name).split("# 飞行伙伴旅行商问题（FSTSP）：数学模型", 1)
    en = "\n".join(line for line in en.splitlines() if not line.startswith("> 本文"))
    for suffix in [" / 实验角色", " / 算法与模型", " / 来源核验"]:
        en = en.replace(suffix, "")
    zh = "# 飞行伙伴旅行商问题（FSTSP）：数学模型" + zh
    notes = r'''
> **实验角色。** 本文对应必须实现的第四个对照方法，不能仅作为背景。学生简化 DP 独立实现。共用 50 组各 12 位客户、忽略单行规则的 OSM 道路时间矩阵、仓库和车辆共同参数。主要对照实验中，起飞准备与回收各为 60 秒；1 秒敏感性设置仅适用于学生 DP。这些是实验设置，并非声称论文原始默认值如此。
>
> **算法与数学表述。** 下列方程定义 MILP，并未给出论文启发式的具体实现。论文对照默认使用其卡车—无人机启发式。来源对应关系和明确的适配见 `ARTICLE_IMPLEMENTATION.md`。MILP 可单独用于小实例验证；必须标明实际方法和求解状态，不能把启发式结果称为已证明最优。论文与学生模型在会合或续航方面的差异必须明确保留。
>
> **来源核验。** 已对照本地 PDF 核验第 3.3 节算法 1–5，用于程序实现；见 `ARTICLE_IMPLEMENTATION.md`。下列 MILP 转录尚未完成逐项核验，程序未将其直接用作求解器输入。若实现 MILP，必须先核验索引、计时约定与大 M 上界。不能由本摘要推定存在电池质量或载荷相关能耗模型。

'''
    zh = zh.replace("## 1. 问题描述", notes + "## 1. 问题描述", 1)
    zh = zh.replace("- 会合必须发生在由卡车服务的客户节点；卡车不得为回收无人机而重复访问节点。",
                    "- 会合可以发生在由卡车服务的客户点或返回仓库；卡车不得为回收无人机而重复访问客户服务节点。")
    zh = zh.replace("- 两种车辆除仓库外都不得访问非客户节点，也不得重复访问客户。",
                    "- 在抽象服务节点模型中，两种车辆除仓库外均不得访问非客户服务节点，也不得重复服务客户。把卡车弧展开为真实道路路径时，可以重复经过道路交叉口和路段；这不构成额外的客户访问。")
    zh = zh.replace("- 无人机在架次中持续飞行（不能中途降落省电，也不能提前到达后等待）。",
                    "- 无人机在架次中持续飞行，不能中途降落以节省电量或等待卡车。")
    write(name, en.strip().removesuffix("---").rstrip(), zh)


ARTICLE_EN = r'''# Mapping the implementation to the paper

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
'''

ARTICLE_ZH = r'''# 实现与论文的对应关系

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
'''

README_EN = r'''# Delivery experiment: truck and drone

The program implements 50 random instances of 12 customers on one map and four scenarios: truck only, the student's exact DP, the same DP with faster launch/recovery, and an independent Murray–Chu (2015) heuristic. Customers are inside OSM buildings; the truck uses actual roads in both directions.

## Running on Windows / PowerShell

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

## Implementation stages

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

## Configuration

All adjustable experiment and styling parameters are in [config.json](config.json). Units are metres, seconds and km/h. Changing `fast_launch_s` / `fast_recovery_s` requires no code changes.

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

## Saved outputs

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

## Time, percentages and comparison limits

Delivery time includes travel, parallel operation, waiting, launch and recovery, and excludes downloading, Python computation and drawing. One coordinated segment takes `launch + max(truck, drone) + recovery`. `solver_runtime_s` is computation time, not delivery time. Shared table preprocessing and initial JIT compilation are recorded separately; do not sum shared preprocessing across the four scenarios as if these were independent costs.

Compute percentage time reduction for each paired instance as `100 * (T_truck_only - T_scenario) / T_truck_only`. For example, 80 minutes instead of 100 means a 20% time reduction. Positive means faster delivery, zero means no benefit, and negative means slower delivery; negative results are not hidden with an absolute value. CSV/JSON column `percentage_change` uses the same formula. The first box plot has four groups of time in minutes; the second has three groups of percentage time reduction and a zero reference line. Both use all 50 instances. Actual sample counts are shown when errors occur; statuses remain in the table.

DP is exact **within the student's simplified model**, not for every rule of the original paper. In particular, it forbids drone recovery at the depot; waiting consumes endurance, while launch/recovery operations do not enter that endurance limit. The article convention also includes recovery in endurance and permits a final drone return to the depot. All parcels are drone-eligible by default; actual masses and energy data are unknown. Differences are listed in `ARTICLE_IMPLEMENTATION.md`. Vehicle speeds are constant; congestion and turning restrictions are not modelled. The map is limited by the downloaded buffer: enlarge it if a route runs into the boundary.

## Validation

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m tools.verify_results results/osm
```

All 17 tests pass: TSP versus exhaustive enumeration, DP versus an independent literal recurrence, waiting and endurance, article-method depot recovery, UAV-ineligible parcels, bidirectional roads, multiple access points splitting one road edge, sampling outside polygon holes, OSM XML import, reproducibility, limiting maps to the first five instances, and repeatable percentage time-reduction calculations.

`results/validation_50` uses a synthetic map. A real `results/osm` batch was also completed: 50 instances of 12 customers, 200 feasible solutions and two box plots on the Helsinki map around `(60.1699, 24.9384)`; after changing the setting, 20 maps for the first five instances were retained. The area has 1587 buildings, of which 1545 pass the conservative access filter. Mean times under the supplied configuration are 18.16 min for truck only, 17.39 for DP, 10.84 for DP with 1-second operations, and 17.69 for the article heuristic. These are results for one area and its assumptions, not a universal assessment of the models.

`tools.verify_results` rechecks saved buildings, road geometry for every path, travel-time matrices, timelines, customer service, percentages and map-file integrity; it saves the report in `validation.json`.
'''

README_ZH = r'''# 配送实验：卡车与无人机

程序在同一地图上生成 50 组随机实例，每组 12 位客户，并运行四种情景：仅卡车、学生的精确 DP、同一 DP 但采用更快的起飞准备与回收，以及独立的 Murray–Chu（2015）启发式。客户位于 OSM 建筑内；卡车沿真实道路双向行驶。

## 在 Windows / PowerShell 中运行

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

## 分阶段实现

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

## 配置

全部可调整的实验与绘图参数位于 [config.json](config.json)。单位为米、秒，速度单位为公里/小时。修改 `fast_launch_s` / `fast_recovery_s` 无需改代码。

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

## 保存的输出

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

## 时间、百分比与比较限制

配送时间包括行程、并行作业、等待、起飞准备与回收，不包括下载、Python 计算和绘图。一个协作段用时为 `launch + max(truck, drone) + recovery`。`solver_runtime_s` 是计算时间，而非配送时间。共同表格预处理与初始 JIT 编译单独记录；不能把四种情景的共同预处理列相加，当作彼此独立的成本。

逐实例配对计算时间缩短百分比：`100 * (T_truck_only - T_scenario) / T_truck_only`。例如从 100 分钟降为 80 分钟，表示时间缩短 20%。正值表示加快，零表示无收益，负值表示变慢，不会用绝对值掩盖负结果。CSV/JSON 的 `percentage_change` 列采用同一公式。第一张箱线图有四组时间（分钟），第二张有三组时间缩短百分比及零基线，两者都使用全部 50 组实例。有错误时显示实际样本数，状态仍保留在结果表中。

DP **仅在学生自己的简化模型内精确**，不涵盖论文全部规则。具体而言，它禁止无人机在仓库回收；等待消耗续航，起飞准备与回收操作不计入该续航约束。论文约定还将回收计入续航，并允许无人机最终返仓。默认全部包裹适于无人机配送，真实质量与能耗数据未知。差异见 `ARTICLE_IMPLEMENTATION.md`。车辆速度恒定，未建模拥堵与转向限制。地图受已下载缓冲区约束；路线接近边界时应扩大缓冲区。

## 验证

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m tools.verify_results results/osm
```

全部 17 项测试通过：TSP 与穷举对照、DP 与独立字面递推对照、等待与续航、论文方法的仓库回收、不适于无人机的包裹、双向道路、多个接驳点分割同一道路边、建筑孔洞外抽样、OSM XML 导入、可复现性、仅绘制前五组地图，以及可重复的时间缩短百分比计算。

`results/validation_50` 使用合成地图。此外已完成真实 `results/osm` 批次：在 `(60.1699, 24.9384)` 附近的赫尔辛基地图上，50 组各 12 位客户、200 个可行解和两张箱线图；修改设置后保留前五组的 20 张地图。区域内有 1587 栋建筑，1545 栋通过保守接驳过滤。使用所提供配置时，平均时间为：仅卡车 18.16 分钟、DP 17.39 分钟、操作各 1 秒的 DP 10.84 分钟、论文启发式 17.69 分钟。这是特定区域与假设下的结果，不是对模型的普遍评价。

`tools.verify_results` 重新检查保存的建筑、所有路径的道路几何、行驶时间矩阵、时间线、客户服务、百分比及地图文件完整性，并将报告保存为 `validation.json`。
'''

ARCH_ZH = r'''# 技术规格说明书

### 1. 目标与模型引用

在同一真实城市区域内实现 Python 实验，确定哪些客户由卡车服务、哪些由无人机服务。学生根据课堂知识自主建立并采用动态规划求解的简化模型见 `Simple_truck_drone_dp_model_en_ch.md`。论文提供独立对照算法，见 `FSTSP_article_model_en_ch.md`。论文方法是必须实现的内容，不仅作为背景。不得以论文模型替代学生模型，也不得把两者均称为 DP。

### 2. 实验设计

围绕可配置的中心坐标下载 OpenStreetMap 道路与建筑轮廓，整个实验固定同一地图和仓库。生成 **50 组随机实例，每组 12 位建筑内客户**。每组在完全相同的数据上运行四种情景：

| ID | 方法 | 每架次起飞准备时间 | 每架次回收时间 |
|---|---|---|---|
| `truck_only` | 精确的仅卡车巡回路线 | 不适用 | 不适用 |
| `simple_dp` | 学生简化卡车与无人机 DP | 60 秒 | 60 秒 |
| `simple_dp_fast` | 同一 DP，重新优化 | 1 秒 | 1 秒 |
| `article` | 独立实现的论文算法 | 60 秒 | 60 秒 |

论文情景的操作时间是统一实验设置，并非声称论文原始默认值如此。记录对原文的适配。敏感性分析同时把起飞准备与回收各从 60 秒改为 1 秒，其余 DP 输入保持不变。重新优化分工与路线，不能直接从旧解中减去时间。不要求扫描中间参数值。整批共尝试 200 次情景求解。

### 3. 地理数据与实例生成

1. 配置中心纬度/经度、区域大小、道路下载缓冲区和仓库。先前建议的赫尔辛基坐标与范围仅为示例。使用适合选定城市的米制投影。
2. 缓存道路与建筑多边形，并记录 OSM 标识、范围与投影。下载周边道路，允许最短路径离开客户抽样区域。
3. 卡车只能沿真实可行驶道路边行进。把边视为双向以忽略单行规则，同时保留连通性、长度和道路几何。必须使用道路最短路径，禁止曼哈顿距离或卡车直线捷径。保存道路边序列供绘图使用。
4. 明确抽样假设：在可用建筑轮廓中等概率不放回抽取 12 栋，再分别在每栋内部随机抽取一个点。排除无效或不可达建筑。若可用建筑不足 12 栋则明确报错，不能改为在整个正方形内任意撒点。
5. 分别保存建筑内客户坐标与道路接驳点。优先使用已绘制的入口/接驳连接，否则明确记录最近道路投影的约定。卡车在道路接驳处交付，不在建筑内部行驶。各方法使用相同接驳/服务约定，并记录新增服务时间。无人机使用客户坐标及起飞/会合节点的道路接驳位置。
6. 仓库位置固定为配置位置，默认采用地图中心附近的道路接驳点。仓库和客户接驳点必须位于同一连通分量。无人机距离采用米制坐标中的直线距离。
7. 求解前，使用可复现种子一次生成并保存全部 50 组实例。四种情景共用坐标、仓库、矩阵和共同参数。记录并固定每组实例中论文方法特有的客户资格数据。

### 4. 配置与架构

采用独立配置文件，当前实现使用 `config.json`。所需默认值为 `n_runs=50`、`n_customers=12`，普通起飞准备/回收为 `60/60` 秒，快速起飞准备/回收为 `1/1` 秒。若要完全忽略操作开销，可将两项快速值都设置为零。内部统一使用秒与米，显式进行速度换算；实现以小时/公里为单位的公式时，在求解器边界转换。1 秒为 1/3600 小时。

开放地图设置、仓库、种子、车辆速度、续航、缓存/输出路径、论文算法设置和求解器时限。速度与续航应为可配置且明确记录的假设或有来源的值，而非任务固定数值。不得虚构电池质量或载荷能耗方程。

建议模块包括 `config`、`geo`、`instances`、`travel_times`、`solvers/truck_only`、`solvers/simple_dp`、`solvers/article`、`experiments`、`plots` 和 `cli`。求解器接收实例数据，不得下载地图或重新生成客户。

### 5. 求解器

- 仅卡车：在共同道路时间矩阵上精确求解 TSP，含返回仓库；12 位客户适合使用子集 DP。
- 两种学生情景：实现学生的递推与可行性规则并恢复路线，仅改变两项操作时间。普通卡车移动时无人机随车携带。保留模型的会合限制，并报告与论文的差异。
- 论文：默认采用原文卡车—无人机启发式作为对照。编码前明确各阶段，并对应 PDF 来源章节。论文 MILP 是独立数学表述，可选用于小实例验证；只求解 MILP 不等于复现启发式。不能把学生 DP 改标签称作论文方法。记录状态、运行时间及适用时的最优性差距，不能声称启发式结果已证明最优。
- 恢复卡车访问顺序与道路路径、无人机架次、等待/操作时间和逐客户车辆分工。按各模型规则验证各解。简化模型的精确解不证明其物理精度与论文相同，也不证明两模型等价。

### 6. 指标与必需输出

配送时间是从共同开始时刻到全部客户完成服务、两种车辆均返仓的模型经过时间。包括行驶、飞行、等待/同步、起飞准备、回收及明确建模的服务时间。排除 Python 执行、下载与绘图；求解器运行时间另记。卡车与无人机同时行进时，不得按串行活动直接相加。

收集结果后生成两张必需的**箱线图**：

1. 绝对配送时间，以分钟计：四个情景组；完整成功批次每组 50 个观测值。
2. 同一实例相对仅卡车基准的时间节省百分比：`100 * (T[r,truck_only] - T[r,s]) / T[r,truck_only]`。正值表示更快，负值表示更慢。显示三个对照组及零参考线；可选的仅卡车组恒为零。使用全部 50 组，先逐实例配对计算百分比，再汇总，不能采用组均值之比。

保存 CSV/JSON，包含实例 ID、种子、情景、完成时间、时间节省百分比、求解器运行时间/状态、客户分工、无人机架次和实际参数。保存全部 200 个解，两张箱线图均使用全部 50 组实例。保存实例与地图缓存。仅为前五组分别在 `routes/instance_NNN/` 目录保存四张路线图，共 20 张，由 `experiment.route_maps=first` 和 `experiment.route_map_limit=5` 配置。卡车路线为蓝色实线，无人机飞行为绿色虚线，生成中心的物理仓库为大黄色星形，客户为红色方块。全部实验与样式参数均置于独立配置。报告有效数量、均值、中位数、四分位数及两种 DP 设置的配对差异。保留未成功状态并披露缺失观测，不得伪造数值或静默删除失败运行。

### 7. 验证与验收

验证已保存的 50 组实例各有 12 位建筑内客户、共享地图与仓库、每组尝试四种情景。检查道路内行驶、反向通过单行道路、接驳点连通性与单位换算。重放各解，检查每位客户恰好服务一次、续航、同步及各模型规则下的返仓。小型手算实例验证 TSP 与 DP，并单独对照来源验证论文实现。允许数值误差时，精确 DP 必须满足 `T_simple_dp_fast <= T_simple_dp <= T_truck_only`，但不保证 DP 与论文方法的优劣顺序。提供可复现输入、两张规定箱线图，以及含依赖安装和单条批量运行命令的 README。运行时间应实测，不能作未经验证的保证。
'''


def main() -> None:
    originals = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in ROOT.glob("*.md")}
    expected = {"README.md", "ARTICLE_IMPLEMENTATION.md", "Simple_truck_drone_dp_model_en_ch.md",
                "FSTSP_article_model_en_ch.md", "Architecture_truck_drone_dp_en_zh_no_model.md"}
    if set(originals) != expected:
        raise ValueError("The root Markdown file list changed; review translation coverage before regenerating")
    if "## English" not in read("Simple_truck_drone_dp_model_en_ch.md"):
        # Do not run the previous language-splitting logic against Russian originals.
        for name in expected:
            path = OUTPUT/name
            content = path.read_text(encoding="utf-8")
            assert content.startswith("# English\n") and "\n# 中文\n" in content, name
        print("Originals are Russian. Existing five English/Chinese copies retained unchanged; review translations manually after source edits.")
        return
    OUTPUT.mkdir(exist_ok=True)
    write("README.md", README_EN, README_ZH)
    write("ARTICLE_IMPLEMENTATION.md", ARTICLE_EN, ARTICLE_ZH)
    architecture = read("Architecture_truck_drone_dp_en_zh_no_model.md")
    en = architecture.split("## English", 1)[1].split("## 中文", 1)[0].strip()
    en = en.removesuffix("---").strip()
    write("Architecture_truck_drone_dp_en_zh_no_model.md", "# Technical specification\n\n" + en, ARCH_ZH)
    model_copies()
    for name, digest in originals.items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, f"Original changed: {name}"
    for path in sorted(OUTPUT.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        en, zh = content.split("\n# 中文\n", 1)
        assert content.startswith("# English\n") and zh.strip()
        assert not re.search(r"[\u0400-\u04ff]", content), f"Untranslated Russian in {path.name}"
        assert not re.search(r"[\u4e00-\u9fff]", en), f"Chinese text before Chinese section in {path.name}"
        assert re.search(r"[\u4e00-\u9fff]", zh), f"Missing Chinese translation in {path.name}"
        assert content.count("```") % 2 == 0, f"Unbalanced code fences in {path.name}"
        for target in re.findall(r"\]\(([^)]+)\)", content):
            if not target.startswith(("https://", "http://", "#")):
                assert (path.parent/target).exists(), f"Broken local link: {path.name}: {target}"
        print(f"Created {path.relative_to(ROOT)} ({len(content)} characters)")
    for name in ["Simple_truck_drone_dp_model_en_ch.md", "FSTSP_article_model_en_ch.md"]:
        original_math = re.findall(r"\$\$.*?\$\$", read(name), flags=re.S)
        copied_math = re.findall(r"\$\$.*?\$\$", (OUTPUT/name).read_text(encoding="utf-8"), flags=re.S)
        assert original_math == copied_math, f"Equation blocks changed: {name}"
    original_commands = re.findall(r"```powershell\n(.*?)```", read("README.md"), flags=re.S)
    copied_commands = re.findall(r"```powershell\n(.*?)```", (OUTPUT/"README.md").read_text(encoding="utf-8"), flags=re.S)
    assert copied_commands == original_commands + original_commands, "README commands changed"
    print("Verified: 5 copies, English first, Chinese second, original files unchanged; equations and commands preserved.")


if __name__ == "__main__":
    main()
