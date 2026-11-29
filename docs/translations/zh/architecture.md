# 程序架构

[英文主文档](../../architecture.md)的完整译文。

## 数据流

`配置 → 地图和客户 → 时间矩阵 → 四种场景 → 独立验证 → 保存解 → 表格和图形`

- `delivery/config.py`：默认值、JSON 合并、参数验证。内部单位为米和秒，km/h 转换为 m/s。
- `delivery/geo.py`：OSM 下载、缓存或本地导入，米制投影、双向路网、建筑筛选、客户抽样、道路接入点投影、最短道路路径和无人机矩阵。客户来自研究方形区域内不同的可用建筑，离道路太远的建筑被排除。先抽取建筑，再抽取建筑内的点，并非按建筑总面积均匀抽样。
- `delivery/models.py`：`Instance`、`Move`、`Solution`。一次动作保存卡车节点列表、可选的无人机客户以及操作时间。节点 0 为实际仓库。
- `delivery/solvers/simple_dp.py`：`RouteTable` 为起点、子集和终点计算 Held–Karp 路径；`StudentDP` 预计算每个联合区段的最佳无人机分配，并求解剩余客户子集递推。集合用位掩码表示，Numba 编译循环，回溯恢复动作。标准与快速操作共享这些表。
- `delivery/solvers/article.py`：从精确 TSP 开始的独立路线重分配启发式，内部不调用自主 DP。
- `delivery/validation.py`：独立于目标函数表重建时间和服务过程，检查每位客户恰好服务一次及各模型的续航约定。实例验证检查建筑包含关系、道路路径和时间矩阵。
- `delivery/experiment.py`：可复现输入准备、配置指纹、四种场景、检查点、汇总导出及绘图组织。
- `delivery/plots.py`：真实道路卡车轨迹、直线架次、路线图和配对箱线图。
- `delivery/__main__.py`：`prepare`、`run`、`demo`、`plot`。`run_experiment.py` 是兼容包装器，安装后的 `truck-drone` 使用同一入口。

## 输出约定

| 路径 | 含义 |
|---|---|
| `effective_config.json` | 实际实验参数 |
| `manifest.json` | 配置指纹、输入来源、Python/包版本 |
| `map.json`、`instances/NNN.json` | 固定几何、客户和时间矩阵 |
| `solutions/NNN_scenario.json` | 目标值、状态、动作、分配和重放时间线 |
| `results.csv`、`results.json` | 每个实例/场景一行：配送时间、运行时间及节省比例 |
| `summary.json` | 均值、中位数、四分位数和配对操作时间敏感性 |
| `jit_timing.json` | 不计入求解时间的编译预热 |
| `routes/`、`plots/` | 选定路线图和汇总图 |
| `run_status.json`、`plot_errors.json` | 批次完成情况和绘图错误 |

`percentage_change = 100 * (truck_only - scenario) / truck_only`，正值表示节省时间。配送完成时间与计算时间不同；计算成本比较还应考虑共享预处理。

## 检查点和工具

已有非空输出不能在不兼容配置下被静默复用。`--resume` 重放验证并复用已保存的解，不重新计算。绘图设置可独立于物理输入修改。`plot` 会重新生成报告，并可能删除配置选择范围之外的路线图；保留档案时应操作副本。

- `python -m tools.verify_results PATH --read-only`：只读审计；省略此标志会写入 `validation.json`。
- `python -m tools.rerun_saved --output PATH`：复制固定输入到独立空目录并离线重算。
- `python -m tools.render_readme_routes`：从保存的解绘制比较；`--experiment`、`--output`、`--instances` 指定输入和输出。
- `python -m tools.check_docs`：检查 Markdown 本地链接、显式锚点和 Git 忽略规则。
- `python -m tools.check_osm_connection`：独立的网络诊断，不属于离线测试。

## 测试与发布

运行 `python -m unittest discover -s tests -v`。测试将小规模精确问题与独立枚举比较，并检查模型边界、路网几何和报告。GitHub Actions 配置为 Python 3.12、Windows 与 Ubuntu；远程结果需推送后才知道。

英文主文档在 `docs/`，完整译文在 `docs/translations/ru/` 和 `docs/translations/zh/`。本地 `local_archive/` 保存历史文档、翻译脚本和论文 PDF，并被 Git 忽略。运行缓存、虚拟环境及非主要实验也被忽略。安装不要求重命名本地目录；计划的 GitHub/项目名称为 `truck-drone-delivery-dp`。
