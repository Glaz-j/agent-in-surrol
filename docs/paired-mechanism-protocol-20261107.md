# PyRUA cells 与逐原语工具：配对实验协议

日期：2026-11-07。实现位于 `repro/paired/`，提示修订版本为 `surrol-text-v2`。这是本仓库在 SurRoL 上的**同模型、同 Robot 原语接口控制实验**；工具侧直接包装公开 Robot 方法，不是完整 RPent runtime 复现。原生 PyRUA `run_openai_agent` 与 cells 执行器保持原样。

历史 [Astra 99/100](../results/astra-20261107/report.md) 使用另一份协议：40 个代码接口调用、rich feedback、on-motion、auto tool choice 和最多 20 次提醒。这里改为 40 个有效模型回复、pure、on-demand、required、0 次提醒，并固定 ActiveTrack 轨迹。**不能直接用新旧成功率之差推断工具接口或模型的因果效果。** 应比较新协议中成对运行的两侧。

## 固定条件

| 项目 | 设定 |
|---|---|
| 计划 | pilot：10 任务 × seed 0 × 2 接口 = 20 局；按 task、seed、cells/primitive_tools 交错串行执行 |
| 模型路由 | 请求 `gpt-6-astra`，high reasoning，最多 8192 输出 tokens；两侧使用同一 endpoint |
| 模型预算 | 最多 40 个 HTTP 200 且含 choices 的回复；finish、纯文本与畸形工具参数仍计回复；HTTP 重试另记 |
| 接口预算 | 没有额外 cell/原语工具次数上限；最后一个允许回复内的工具批次执行完毕，再阻止下一次模型请求 |
| 物理预算 | 9 个任务最多 50 步，ActiveTrack 500 步；双臂模型运行预算 1200 秒，其余 600 秒；外进程 hard timeout 再加 60 秒 |
| 信息条件 | 两侧共享当前 exact-state 与专家知识 adapter；这不是去特权观测实验 |
| 反馈/图像 | pure、on-demand；代码可 display，工具 image/artifact 将同一返回值显示为图片；不重复整套方法说明到工具 schema |
| 隔离 | 每局独立进程、仿真和 workspace；无 episode reset、无跨局技能库；Linux/WSL watchdog 回收该局进程组 |

版本化修订同时用于两侧：BiPegTransfer 任务卡改为一个 tracked block；知识说明改为 success 测量 object base，place_point 是 adapter targeting heuristic。v2 还修正 ECM 的“没有图像”旧文字，并替换旧的 ActiveTrack 系统熵说明。ActiveTrack 仅在 host boot 时固定原先的 seed(None)，记录完整轨迹与初态 hash；诊断文件留在 workspace 外，不进入模型观测。物理原语和成功函数没有改变。

## 完成与评分

`manifest.json` 冻结全部计划、接口/预算参数、Python 与关键包版本，以及新包、adapter、知识、上游源码和 SurRoL 资产内容 hash。Git 中单纯提交结果不会使 resume 失败；配置、环境版本或相关文件内容变化会拒绝续跑。suite 的 kernel lock 覆盖计划、执行和汇总。

每局保留 `process.json`、`execution.json`、进程日志、result、模型响应、代码/工具与 ledger。任何已有终态都不会自动重跑或覆盖，包括失败与基础设施错误。有启动/输出痕迹但没有可信退出记录时标为 `unknown_process`，不根据 PID 消失推断可以重新启动。

每个配对核对初始 scene、公开 observation、初始图像、ActiveTrack 全轨迹及共同 prompt 内容 hash。缺失证据或 `pair_mismatch` 不算合格完成；两侧工具 schema 本就不同，分别保存 hash。固定分母包含全部计划局，未完成时不报告“已完成 benchmark”。

评分使用环境判据。`completed`、`timeout`、`malformed` 是允许的原生终态；malformed 属于模型格式结果，不伪装成基础设施故障。环境 success 与退出状态单列：若完整有效记录表明 timeout 前已触发 sticky success，仍计环境成功；仅有外层杀进程、没有完整判分证据时不能猜测成功。汇总的 `valid_environment_successes` 和 `observed_success_fraction_planned` 使用这个口径，`completion_status_counts` 单独报告退出状态。

每次 HTTP 尝试记录请求路由与 provider 返回的 model 字段。非 fake 运行在每局结束时核对 response journal 与 generation 记录、请求/回复计数，并要求每条有效回复的返回 model 恰好等于 manifest 的请求模型，且有 usage 字典、token 字段是非负整数。缺失、变更或不一致时保留已尝试的单元，标记 `provider_audit_failures` 并立即停止后续单元；resume 也不能绕过该门槛。没有完整响应证据的外层 timeout 仍单列 timeout，同时阻止后续启动。此门槛只核对 provider 声明，不能独立证明底层模型身份。原始 input/output/cached/reasoning tokens 与失败尝试保留；目前 `cost_usd=null`，未取得账单或固定价格口径前不编造实际金额。

## 根目录命令

以下在已配置的 WSL 环境执行。计划模式不调用模型；默认省略 `--run/--fake` 也只生成计划。真实运行需已有本地 bridge，凭据通过本地 launcher 注入，不写入 argv 或 manifest。

```bash
cd /mnt/e/so101/project_trials/pyrua-surrol
export PYTHONPATH="$PWD:$PWD/resources/external/PyRUA-Lean-main/src"
/home/robotics/projects/pyrua-surrol-compatible-env/bin/python -m repro.paired.suite \
  --out runs/astra-paired-pilot-20261107 --plan-only

/home/robotics/projects/pyrua-surrol-compatible-env/bin/python scripts/run_with_local_proxy.py \
  repro.paired.suite --out runs/astra-paired-pilot-20261107 --run --resume \
  --base-url http://127.0.0.1:18317/v1
```

不调用 provider 的全任务管线检查使用另一个全新输出目录：

```bash
export PYTHONPATH="$PWD:$PWD/resources/external/PyRUA-Lean-main/src"
/home/robotics/projects/pyrua-surrol-compatible-env/bin/python -m repro.paired.suite \
  --out _internal/paired-fake-20261107 --fake
```

fake 会实际启动每个仿真，但假 planner 只调用 finish，不尝试解题；20 局均不成功是预期行为。`experiment_kind=fake_integration`、`is_model_benchmark=false`，即使配对检查合格也不是 Astra 方法结果。

pilot 通过并冻结后，全量控制实验可在**新目录**预声明 `--seeds 0-9`，得到 200 局；plan 与 run 两条命令都应带同样的 seeds 参数。pilot 保留，不能按表现挑选并拼接到另一份计划。seed 0–9 已有历史实验与调试信息，只适合 development/历史条件控制；论文泛化结论还需要独立预声明的新 seeds/布局、消融和公平搜索预算。

协议测试：`python -m unittest discover -s tests -p 'test_paired*.py' -v`。正式模型结果以实际冻结 manifest 和完整原始记录为准，本文不代表已经完成真实 pilot 或 200 局对照。
