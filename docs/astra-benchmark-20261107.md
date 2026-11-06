# Astra SurRoL 全任务基线：2026-11-07

## 状态与范围

本轮先复现当前仓库的全部 **10 个 SurRoL 任务 × seeds 0–9 = 100 局**。
正式结果目录为 `runs/astra-current-adapter-20261107/`；`runs/astra-smoke-20261107/`
是安装与模型连通性检查，独立保存，不计入正式 100 局。

这是 **当前特权状态适配器的 Astra 基线**，不是原论文全部模拟器复现，也不是非特权视觉基线。
原生 PyRUA 的 `pyrualean.play`、`openai` runtime、持久 Python cells 和沙箱执行保留不变。
尚未完成的结果不当成完整 benchmark，进度和最终分母以运行 manifest 为准。

## 已完成结果

正式 100 局均已结束，独立报告器验证了计划、逐局终态、模型请求配置、消息/工具账本、
token 累加和原始文件哈希。**99/100** 通过：9 个目标任务合计 **89/90**，
ActiveTrack **10/10** 存活至 500 步。唯一失败为 **BiPegTransfer seed 4**；
没有缺失、超时、provider error 或基础设施错误，没有替换失败或按表现重跑。

ActiveTrack 的 10 局均由一个 track 调用覆盖完整 500 步，逐局均值的平均为
**2.4886 px**，记录到的最大单点误差 **102.626 px**（包含起始视野误差）。
这些轨迹未按名义 seed 配对，不能与旧轨迹作逐 seed 因果比较。

总计 **3,988,356 tokens**（输入 3,954,539，其中缓存输入 2,520,448；输出 33,817）。
每局平均约 39,884 tokens；此处是 provider 上报的 usage，不是账单估计。
逐任务结果、质量指标、成本覆盖与审计哈希见
[完整报告](../results/astra-20261107/report.md)和[JSON](../results/astra-20261107/report.json)。

复现运行的代码 commit 为 `d66e8f6a55880740650693d283c11c156fccc100`，
冻结 manifest 为 `bc8c24acdc3c49559450313454bf057abd2c70ef95a0a4220adeffcde2d6f6f5`。
批量 runner 最终退出码为 1，表示未达到 100% 成功率；各局均有正常终态，
独立审计的 `complete_benchmark=true`，不能据退出码把这批当中断后重跑。

唯一失败的[逐步证据与诊断计划](astra-bipeg-failure-analysis-20261107.md)已单独记录。
该审计还发现旧任务卡和双臂知识文本存在两处目标描述不一致；本批保留原文本以冻结条件，
后续配对实验将对双方统一修正并记录新协议，不能悄悄回写本批提示词。

## 事先固定的协议

| 项目 | 设置 |
|---|---|
| 模型 | `gpt-6-astra`，本地 EasyCLIProxyAPI 实测返回相同模型名 |
| 推理请求 | `reasoning_effort=high`，同时写入 PyRUA 元数据 |
| 原生执行器 | 固定 PyRUA-Lean `20dbb21e823030077ff4ddd4463cb91e36277515`，`--runtime openai --arm cells` |
| SurRoL | `a903fa6de40b41e1cad12ddd2d4a6758ec78e817` |
| 环境 | CPython 3.11.17，`requirements-local-20261107.txt`，正常依赖解析且 `pip check` 通过 |
| 观测与知识 | 当前 adapter 真值状态及已有专家知识；`rich`、`on-motion` |
| 预算 | 40 tool turns；双臂 1200 s，其余 600 s；每回复最多 8192 tokens，最多 20 次无工具调用提醒 |
| 仿真步数 | 9 个任务各最多 50 步；ActiveTrack 最多 500 步 |
| 并行 | 2 个独立 episode 进程 |
| 跨 episode 记忆 | 无；每局独立 workspace |
| 主要分母 | 固定计划 100 局；报告成功、终态、缺失和基础设施故障数量 |
| 预算耗尽 | 计入失败，不因表现不好重新生成解答 |
| 基础设施故障 | 保留终态及原始轨迹；不自动把已执行局替换成成功结果 |
| 判定 | 模拟器独立判定，模型 `finish(success)` 自述不能覆盖环境结果 |

ActiveTrack 单独报告 survived 和误差。其上游 `Trajectory(seed=None)` 使用系统熵，
此轮同名 seed 不代表与旧结果相同轨迹；不能做逐 seed 配对推断。

## 与旧 DeepSeek 84/100 的差异

不能把两个汇总相减后称为模型因果提升：runtime 从 Claude 换为原生 OpenAI loop；
当前知识文档已加入历史 PegTransfer 失败后的提示；推理和输出配置显式固定；
兼容环境中的两项机器人依赖版本有所调整。旧模型网关已不可用，也没有在本轮重跑旧模型。
当前结果用于建立可继续实验的冻结基线；严格模型配对需要恢复相同知识、runtime 与环境条件。
详见 [原生复现审计](native-reproduction-audit.md) 和 [环境验收](local-setup-20261107.md)。

## 本地代理与启动

本机 EasyCLIProxyAPI 监听 Windows `127.0.0.1:8317`。WSL NAT 无法直接访问该回环地址，
因此 `scripts/wsl_proxy_bridge.py` 在 WSL `127.0.0.1:18317` 接收请求，通过 Windows Python
子进程 stdio 转发到现有代理。只绑定回环，不改变防火墙或原代理配置，不改写模型请求内容。
真实代理密钥仅在 Windows worker 读取，WSL 使用独立本地 token；密钥不进入命令行或 Git。

原生 runtime 使用 Chat Completions 工具格式。本地代理已实测支持 Astra function call 并返回
`resp_*` 请求 ID；直接 Responses 请求也已成功。官方 Astra 工具接口为
[Responses](https://developers.openai.com/api/docs/guides/latest-model#gpt-6-astra-update-api-and-model-parameters)，
这里的 Chat Completions 兼容行为属于所用代理，不能外推成官方端点支持相同工具调用。

桥接服务已启动后，在 WSL 中运行：

```bash
cd /mnt/e/so101/project_trials/pyrua-surrol
/home/robotics/projects/pyrua-surrol-compatible-env/bin/python \
  scripts/run_with_local_proxy.py repro.code_as_action.play_suite \
  --runtime openai --model gpt-6-astra --reasoning high \
  --base-url http://127.0.0.1:18317/v1 \
  --openai-extra-body '{"reasoning_effort":"high"}' \
  --openai-max-tokens 8192 --openai-nudges 20 \
  --feedback rich --images on-motion \
  --budget-s 600 --bimanual-budget-s 1200 --max-turns 40 \
  --timeout-s 1500 --seeds 0-9 --jobs 2 \
  --out runs/astra-current-adapter-20261107
```

中断后用相同配置加 `--resume`。配置或代码指纹不同会拒绝复用。
原始生成程序、模型消息、工具轨迹、环境判定与固定计划都保存在结果目录。
摘要只用于浏览；论文数字需从逐局产物重新核算。

## 后续验收

完成并推送这批全任务基线后，继续核对持久 cells、选择反馈、调用预算等原生机制，
审计 SurRoL 官方状态观测与 adapter 额外信息的边界，并建立可复现轨迹的配对对照。
原论文 §3.1 和表 1 允许 state、success flag/`robo.done`；RoboDojo 的 RGB-only 与隐藏终局
成功是该 benchmark 的专属协议，不能当作所有 PyRUA 复现的硬条件。
[PyRUA-Lean 论文](https://arxiv.org/html/2610.01939v2)

因此本项目可在声明清楚的 SurRoL 状态观测条件下完成原生机制复现，再做工具调用对照、
开发/测试隔离及创新实验。当前 adapter 的私有抓取约束、人工抓放补偿和专家知识仍须
公开、固定并做必要消融。全新纯视觉 adapter 属于可选增强，不作为本轮必选前置工作。
不能由本轮通过直接宣布原论文全部 benchmark 或研究目标完成。
研究矩阵见 [前沿方法与路线](research-directions-20261107.md)。
