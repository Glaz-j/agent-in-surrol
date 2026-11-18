# PyRUA-SurRoL

**A controlled evaluation of Astra-powered robot agents across ten SurRoL tasks.**

在相同 Astra 路由、结构化状态与机器人原语下，比较直接工具调用、ReAct、Code as Policies、CodeAct 和原生在线 PyRUA-Lean，覆盖单臂、双臂、相机运动和目标跟踪。

## 当前论文

**[What Do Robot Agents Control? Evidence from Ten SurRoL Tasks](paper/evaluation/main.pdf)**

吴昭烨（Zhaoye Wu），厦门大学信息学院。ICLR 版式项目预印本，2026 年 11 月 18 日。

在十项任务各十个正常初态上，Astra 高推理档的直接工具调用与原生在线 PyRUA 都完成了 100/100，ReAct 完成 99/100。在一次相机跟踪中，智能体按指南调用跟踪器，随后由跟踪器完成 500 步纠偏。在一次双臂移交中，指南规定搬运后重读抓取点，接收臂先闭合、供体再释放。PyRUA 用现场抓取点计算接近和下降目标，由局部控制器执行运动。PyRUA 在全部配对场景中少用了 283 次模型请求。图 1 用离线回放展示双臂移交，图 3 对齐两个接口各阶段的模型请求，图 4 汇总逐场景耗时与成本，附录 M 列出每项任务的请求降幅。

另做了 100 次冻结 CaP 部署。每项任务复用一份开发时生成的程序，完成 90/100，逐场景生成完成 88/100。两处差异都在 BiPegTransfer，NeedleRegrasp 两组均为 0/10。[逐任务数据与配对记录](results/agent-evaluation-frozen-cap-v1-20261118/README.md)

| 高推理档 | 正常场景 | 等义改写 | 执行扰动 | 三次均完成的场景 |
|---|---:|---:|---:|---:|
| 直接工具调用 | 100/100 | 100/100 | 95/100 | 20/20 |
| ReAct | 99/100 | 100/100 | 96/100 | 20/20 |
| Code as Policies | 88/100 | 87/100 | 79/100 | 18/20 |
| CodeAct | 89/100 | 79/100 | 88/100 | 14/20 |
| 原生在线 PyRUA-Lean | 100/100 | 99/100 | 98/100 | 19/20 |

全部 2,700 次运行已完成并审计。基础面板由十项任务各十个场景组成；改写和扰动复用这些初态，三次生成覆盖预选的 20 个场景。各方法共享派生几何目标、运动原语与跟踪控制器。

- [逐任务模型请求差与 BiPegTransfer 配对轨迹](results/agent-evaluation-task-requests-v1-20261118/README.md)
- [论文与重建说明](paper/evaluation/README.md)
- [完整统计与图表](results/agent-evaluation-analysis-2700-v1-20261118/README.md)
- [全量运行与 156 例未确认完成的审阅索引](results/agent-evaluation-outcomes-2700-v1-20261118/README.md)
- [冻结协议与 91 批原始证据](results/agent-evaluation-formal-v1-20261117/README.md)
- [方法适配卡](docs/surrol-agent-evaluation-method-cards-v1-20261117.md) · [预登记分析方案](docs/surrol-agent-evaluation-analysis-plan-v1-20261117.md)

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

[论文重建说明](paper/evaluation/README.md)给出从完整数据生成 PDF 的命令。最终覆盖情况见[实验账本](results/agent-evaluation-formal-v1-20261117/progress.md)。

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
