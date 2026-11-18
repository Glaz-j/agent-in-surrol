# 本机 SurRoL 环境验收（2026-11-07）

当前正式评测的[冻结源码与资源封存](../results/agent-evaluation-source-capsule-v1-20261118/README.md)
保留了协议要求的原始字节及已登记修订。历史运行中模板的 CRLF、已安装副本的 LF 和
安装位置定位文件分别计入源码身份；通用安装成功不等于已恢复这些逐字节身份。
封存说明给出独立校验与历史路径要求，不修改正在运行的环境。以下为原安装验收记录。

本次在 Windows 主机的 WSL Ubuntu 22.04 中配置独立环境，未修改其他机器人项目环境。
SurRoL 与 PyRUA-Lean 固定到本仓库原有版本；安装检查与模型实验分开保存。
本文的 oracle / 专家数字不代表 Astra 的效果。

## 版本与环境

| 项目 | 实际版本 / 路径 |
|---|---|
| 本仓库起点 | `8f2b80bb651396b1d855adefc607d33d500ef63c` |
| SurRoL | `a903fa6de40b41e1cad12ddd2d4a6758ec78e817` |
| PyRUA-Lean | `20dbb21e823030077ff4ddd4463cb91e36277515` |
| Python | CPython 3.11.17 |
| 仓库（WSL） | `/mnt/e/so101/project_trials/pyrua-surrol` |
| 正式兼容环境 | `/home/robotics/projects/pyrua-surrol-compatible-env` |
| 历史依赖诊断环境 | `/home/robotics/projects/pyrua-surrol-env` |
| 图形 | EGL 1.5；Mesa 23.2.1；D3D12 NVIDIA GeForce RTX 5070 |

`requirements-local-20261107.txt` 是兼容环境的完整包版本表，包含 Gymnasium 与原生
PyRUA `play` 所需的 `mcp` 1.x、`httpx`、`uvicorn`；不包含模型凭据或 editable 本地路径。

## 可重建安装

在 Linux / WSL shell 中运行；`uv` 可使用本机已安装的 `/usr/local/bin/uv`。

```bash
cd /mnt/e/so101/project_trials/pyrua-surrol
bash scripts/setup_third_party.sh
uv venv --python 3.11.17 /home/robotics/projects/pyrua-surrol-compatible-env
uv pip install --python /home/robotics/projects/pyrua-surrol-compatible-env/bin/python \
  -r requirements-local-20261107.txt
uv pip check --python /home/robotics/projects/pyrua-surrol-compatible-env/bin/python

export PYTHONPATH="$PWD:$PWD/resources/external/PyRUA-Lean-main/src"
/home/robotics/projects/pyrua-surrol-compatible-env/bin/python \
  -m repro.pyrualean_plugin.install
/home/robotics/projects/pyrua-surrol-compatible-env/bin/python \
  -m repro.code_as_action.selftest_plugin
```

本次 Windows Git 的 `core.autocrlf=true` 会把 shell 文件检出为 CRLF。
因此初次安装实际使用 `git -c core.autocrlf=false clone` 拉取两个上游，再分别 checkout
上述 SHA，执行与 `setup_third_party.sh` 相同的固定版本操作。新机器建议以
`git -c core.autocrlf=false clone` 获取本仓库，再执行上述脚本。已存在环境时不要覆盖，
可换一个新环境目录重建。

## 历史依赖冲突与修复边界

原 `requirements.txt` 与 `requirements-lock.txt` 同时指定 NumPy 1.26.4 和
roboticstoolbox-python 1.5.0；后者要求 pgraph-python >=1.0.0，而 pgraph-python 1.0.0
要求 NumPy >=2.0。正常解析会失败。此外原 requirements 未列出适配层直接使用的 Gymnasium，
原 lock 含已失效的旧机器 editable 绝对路径。

为诊断历史复现，先从原 lock 去掉 editable 行，以 `--no-deps` 安装到独立历史环境，
补齐 Gymnasium 和原生 runtime 依赖。它完成了实际仿真检查，但 `uv pip check` 明确报告
上述 NumPy / pgraph 冲突，不能称为依赖一致的稳定安装方案。

正式兼容环境仅将历史环境中的以下两项降级，其余冻结版本保持相同：

| 包 | 历史诊断环境 | 兼容环境 |
|---|---:|---:|
| roboticstoolbox-python | 1.5.0 | 1.4.4 |
| pgraph-python | 1.0.0 | 0.6.5 |

兼容环境通过正常解析安装，`uv pip check` 报告 `All installed packages are compatible`。
这是环境兼容修复，不能写成与历史软件环境完全相同。未修改主 `requirements.txt`、上游
SurRoL 源码或任务物理参数。

包约束来源：[roboticstoolbox-python 1.5.0](https://pypi.org/pypi/roboticstoolbox-python/1.5.0/json)、
[roboticstoolbox-python 1.4.4](https://pypi.org/pypi/roboticstoolbox-python/1.4.4/json)、
[pgraph-python 1.0.0](https://pypi.org/pypi/pgraph-python/1.0.0/json)、
[pgraph-python 0.6.5](https://pypi.org/pypi/pgraph-python/0.6.5/json)。

## 安装验收

本地完整日志和包冻结记录位于 `runs/setup-20261107/`，该目录通过本机
`.git/info/exclude` 排除，不包含在提交中。以下结果来源于实际执行，不是静态 import 检查。
可提交的完整验收数据、版本表、pip check 原文与日志 SHA-256 摘要保存在
[`results/environment/20261107-compatible.json`](../results/environment/20261107-compatible.json)。

- 历史诊断环境：10 个任务的 seed 0 oracle 10/10，专家 10/10，插件 host / metrics 3/3。
- 兼容环境：10 个任务的 seed 0 oracle 10/10；前 9 个任务的完整 oracle 输出字典与历史
  环境一致（success、steps、goal_dist）。ActiveTrack 轨迹随机性单独处理。
- 兼容环境：专家 seed 0 的单臂 4/4、双臂 2/2、ECM 2/2、跟踪 2/2，共 10/10；
  插件 host / metrics 3/3，三个 episode 均 `status=completed`。

| 验收项 | 历史诊断环境 | 正式兼容环境 |
|---|---:|---:|
| 包约束检查 | 1 处冲突 | 88 包一致 |
| oracle：10 任务 × seed 0 | 10/10 | 10/10 |
| 专家：10 任务 × seed 0 | 10/10 | 10/10 |
| 插件三种后端 / 结果消费 | 3/3 | 3/3 |

原始证据：`oracle-compatible-seed0.log`、`plugin-compatible-selftest.log`、
`expert-compatible-{psm,bimanual,ecm,track}-seed0.log`；JSON 汇总为
`compatible-validation-summary.json`，环境检查为 `compatible-check.log`。

ActiveTrack 使用“完成 500 步且未丢失目标”的 survived 口径，并单列像素误差。
它不是与其他九个 GoalEnv 相同的成功事件；不同进程即使 seed 相同也不保证轨迹配对。
安装验收的小样本仅证明环境和接口工作，不能作为论文方法有效性的统计结论。

## 本机完整参考策略复测（seeds 0–9）

随后在正式兼容环境中对 10 个任务分别复测官方 oracle 与仓库手工专家，每组 100 个
episode。逐 cell 结果、失败 seed、原始日志哈希与执行代码哈希保存在
[`20261107-compatible-reference.json`](../results/environment/20261107-compatible-reference.json)。

| 任务 | 官方 oracle | 手工专家 |
|---|---:|---:|
| NeedleReach | 10/10 | 10/10 |
| NeedlePick | 10/10 | 10/10 |
| GauzeRetrieve | 10/10 | 10/10 |
| PegTransfer | 10/10 | 10/10 |
| NeedleRegrasp | 9/10 | 10/10 |
| BiPegTransfer | 8/10 | 9/10 |
| ECMReach | 10/10 | 10/10 |
| MisOrient | 9/10 | 10/10 |
| StaticTrack | 10/10 | 10/10 |
| ActiveTrack（survived） | 10/10 | 10/10 |

oracle 失败为 NeedleRegrasp seed 3、BiPegTransfer seeds 4/5、MisOrient seed 6；
专家失败为 BiPegTransfer seed 4。汇总为 oracle 96/100、专家 99/100，但该汇总混合了
GoalEnv 成功与 ActiveTrack 存活，应优先使用上面的逐任务表。

历史诊断环境的同批 100 个 oracle episode 也已完成。两个环境的 90 个非 ActiveTrack
episode **完整结果字典相同**（success、steps、goal_dist、task、seed）。这扩大了两处
包版本调整的行为一致性证据，仍不证明所有随机种子或所有库功能都等价。
