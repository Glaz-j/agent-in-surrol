# PyRUA-SurRoL

**A controlled evaluation of Astra-powered robot agents across ten SurRoL tasks.**

在相同 Astra 路由、结构化状态与机器人原语下，比较直接工具调用、ReAct、Code as Policies、CodeAct 和原生在线 PyRUA-Lean，覆盖单臂、双臂、相机运动和目标跟踪。

## Current study: online-agent evaluation

**当前目标是完成评测论文，比较成功率、请求推理强度、资源用量、耗时与稳定性。** 正式协议包含五方法 × low/medium/high，以及等义指令、执行扰动、重复生成三个独立面板，共 2,700 次正式运行。基础数据是十任务各十个初始场景；跨方法、推理配置和面板的运行次数不等于独立场景数量。

| 入口 | 内容 |
|---|---|
| [已审计进度](results/agent-evaluation-formal-v1-20261117/progress.md) | 已发布批次、完整覆盖分母、成功/失败与请求用量；这是当前进度的唯一维护入口 |
| [正常、改写与扰动面板完整分析](results/agent-evaluation-analysis-2500-v1-20261118/README.md) | 绑定前 2,500 次运行的描述性结果、四张图、计时汇总与完整失败审阅索引；最终配对统计仍待生成稳定性面板完成 |
| [冻结协议与原始证据](results/agent-evaluation-formal-v1-20261117/README.md) | 不可变场景、方法、预算、运行顺序与逐批证据 |
| [正式工作清单](docs/surrol-agent-evaluation-workplan-v1-20261117.md) | 论文逻辑、必做面板与可选扩展边界 |
| [方法来源与适配卡](docs/surrol-agent-evaluation-method-cards-v1-20261117.md) | 保留机制、接口差异、原生在线与固定程序回放的区分 |
| [预登记分析方案](docs/surrol-agent-evaluation-analysis-plan-v1-20261117.md) | 配对比较、用量、时间、鲁棒性与生成稳定性分析 |
| [评测论文工作稿与构建说明](paper/evaluation/README.md) | ICLR 版式 LaTeX、PDF、图表与绑定的数据快照；目前不是完整评测终稿 |

评测论文题目为 **Evaluating Astra-Powered Robot Agents in SurRoL: Success, Reasoning Effort, and Execution Cost**。作者为 **Zhaoye Wu（吴昭烨），School of Informatics, Xiamen University（厦门大学信息学院）**。

正式实验仍在进行。工作稿只使用其说明中明确绑定的已审计快照；新发布批次不会自动改变旧 PDF。全部正式矩阵完成后再给出最终方法排名、统计比较与配置建议。所有组使用包含派生几何信息的共同接口，因此结果解释限定在该信息条件下。

当前核心评测仅使用 SurRoL；ASPIRE、GEPA 和新的恢复算法不是完成论文的前置条件。此前研究与原始结果见历史归档；历史固定程序回放成绩不填入当前在线评测表。

## Reproduce the current evaluation

当前评测的环境版本与本地启动方式见[安装及验证说明](docs/local-setup-20261107.md)。
[方法卡](docs/surrol-agent-evaluation-method-cards-v1-20261117.md)解释五种接口的保留机制；
[冻结协议](results/agent-evaluation-formal-v1-20261117/protocol.json)记录场景、运行顺序、预算与扰动。

重建已发布批次的账本不需要模型调用或启动仿真：

```bash
python scripts/aggregate_agent_evaluation_campaign.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases results/agent-evaluation-formal-v1-20261117 \
  --out NEW_AGGREGATE.json --progress NEW_PROGRESS.md
```

[评测论文构建说明](paper/evaluation/README.md)给出当前工作稿绑定的数据、图表、编译及排版审阅记录。
分析和绘图使用已审计数据；未完成矩阵不能生成最终统计稿。
完整评测仍在进行，进度统一维护在[实验账本](results/agent-evaluation-formal-v1-20261117/progress.md)。

## Repository map

| Directory | Purpose |
|---|---|
| `paper/evaluation/` | 当前 ICLR 格式评测论文、数据绑定与构建工具 |
| `repro/agent_evaluation_campaign/`, `repro/agent_evaluation_panels/` | 正式实验运行、场景与扰动协议 |
| `repro/pyrualean_plugin/`, `repro/code_as_action/` | 原生在线 PyRUA 与共享 SurRoL 控制接口 |
| `scripts/` | 批次审计、证据发布、统计、计时汇总与绘图 |
| `results/` | 已发布原始证据、独立审计、分析快照与失败审阅 |
| `runs/` | 本地运行目录与过程证据 |
| `docs/` | 方法卡、冻结方案、安装说明与历史研究记录 |

## Historical studies

- [此前研究与全部阶段记录](docs/research-history-through-20261118.md)：程序恢复、离线复用、预算优化与原始报告入口。
- [此前恢复与复用论文](paper/README.md)：历史稿件、结果和重建命令。
- [早期项目说明](HISTORY.md)：最初的集成记录和环境使用方式。

历史成果保留供追溯，当前在线评测的结果表只使用本次冻结协议下的正式运行。

## Upstream work

Built on [SurRoL](https://github.com/med-air/SurRoL) and [PyRUA-Lean](https://github.com/DAGroup-PKU/PyRUA-Lean). Pinned revisions are `a903fa6de40b41e1cad12ddd2d4a6758ec78e817` and `20dbb21e823030077ff4ddd4463cb91e36277515`, respectively. Upstream dependencies and retained audit snapshots keep their original licenses (SurRoL: MIT; PyRUA-Lean: Apache-2.0).

Please cite the project preprint and the relevant upstream papers; bibliographic entries are in [paper/references.bib](paper/references.bib).
