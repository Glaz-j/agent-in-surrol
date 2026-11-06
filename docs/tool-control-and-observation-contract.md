# SurRoL 的逐原语工具对照与观测契约

核验日期：2026-11-07。状态：只读调查与下一轮设计，**未改动本轮 Astra 100 局的实验代码、上游、依赖或协议**。本文不是新增实验结果。

本地核验版本：PyRUA-Lean `20dbb21e823030077ff4ddd4463cb91e36277515`；SurRoL `a903fa6de40b41e1cad12ddd2d4a6758ec78e817`。PyRUA 官方安装文档指定论文使用的 RPent 为 `886b3b2`。下述 RPent 行号均指该提交，不使用持续变化的 main 代替论文版本。

## 1. 原论文的 tool-calling 在哪里

结论：`cells` 与 `program` 都是代码接口，不能把两者比较称为 tool-calling 对照。PyRUA 源码 `src/pyrualean/arms.py:48` 的 `ARMS` 只有这两项；`evaluation/rpent.py:9` 是外部 RPent 工具实验记录的只读解析器，不负责启动工具基线。

RPent 提交依据来自本地 `resources/external/PyRUA-Lean-main/docs/getting-started/quickstart.md:21–24`，也见官方 [Quick Start](https://dagroup-pku.github.io/PyRUA-Lean/docs/getting-started/quickstart/) 和 [LIBERO 文档](https://dagroup-pku.github.io/PyRUA-Lean/docs/robots/libero/)。固定提交下的调用链如下。

| 环节 | 固定源码 | 已核实行为 |
|---|---|---|
| CLI | [rpent/cli/main.py:132](https://github.com/RLinf/RPent/blob/886b3b2/rpent/cli/main.py#L132) | `--planner codex`；443 行构造 planner，555/572 行构造 robot toolkit，594 行 `planner.solve(...)`。 |
| planner 工厂 | [rpent/planner/base.py:222](https://github.com/RLinf/RPent/blob/886b3b2/rpent/planner/base.py#L222) | 选择 `CodexPlanner`。 |
| Codex 运行 | [rpent/planner/codex.py:160](https://github.com/RLinf/RPent/blob/886b3b2/rpent/planner/codex.py#L160) | 启动同进程 HTTP MCP；277 行经 `openai_codex.Codex` 驱动 Codex，调用 `thread_start`/`thread.turn`。 |
| MCP 工具描述 | [http_mcp_server.py:94](https://github.com/RLinf/RPent/blob/886b3b2/rpent/planner/utils/http_mcp_server.py#L94) | 从 `toolkit.get_tools_spec()` 将 `name`、`description`、`input_schema` 交给 MCP；107–114 行调用同一 toolkit 的 `execute_tool`。 |
| schema/handler 注册 | [rpent/tools/toolkit.py:206](https://github.com/RLinf/RPent/blob/886b3b2/rpent/tools/toolkit.py#L206) | `add_tool(name,spec,handler)` 注册；253 行提供 schema，257 行分发并记录状态。 |
| LIBERO 实例 | [robots/libero/tools.py:1182](https://github.com/RLinf/RPent/blob/886b3b2/robots/libero/tools.py#L1182)、[toolkit.py:73](https://github.com/RLinf/RPent/blob/886b3b2/robots/libero/toolkit.py#L73) | 显式 `TOOLS_SPEC` JSON schema；toolkit 将其绑定到原语或只读状态 handler。 |

这说明“原论文 tool-calling”是 RPent 的原语工具接口，并不是 PyRUA 的 `program`。SurRoL 不在论文主实验的三个套件中；我们是在 SurRoL 上复现机制与对照设计，不能将其表述为已复现论文全量 benchmark。当前运行使用官方支持的 OpenAI-compatible loop；这与论文的 Codex runtime 路径也应分别记录。

## 2. 不修改上游 runtime 的实现方案

建议在本仓库新增 `PrimitiveToolkit` 和独立入口，复用 `pyrualean.openai_runtime.run_openai_agent`。先在 ignored `_internal/prototypes` 验证，当前正式 100 局完成前不修改 `repro`。这是下一轮方案，尚不意味着工具基线已完成。

不能把 `SurrolBackend` 或 RPent `Toolkit` 直接塞进 runtime：前者缺少工具 schema 与 episode 字段；后者返回的是 RPent `ToolResult`，而此 runtime 需要 PyRUA `ArmResult`，并读取 `.robo` 等额外字段。包装器所需最小协议是：

```text
get_tools_spec() -> [{name, description, input_schema}, ...]
execute_tool(name, arguments) -> pyrualean.arms.ArmResult
robo                         # 同一个 SurrolRobot / EcmRobot
finish                       # 未结束时 None；结束时 status/summary
turns                        # 工具执行记录，不等同 LLM calls
turn_budget_exhausted         # 是否发生工具预算拒绝
```

`src/pyrualean/openai_runtime.py:114–127` 将上述 schema 转为 OpenAI function 格式，324 行读取 schema，535–589 行逐个执行回复内的工具，624 行读取 `turns`。`arm` 是结果标签，runtime 本身没有 `ARMS` 检查；但是 `play.py:507–508`、603 行硬编码合法 arm 和 `ArmToolkit`，所以不应只加一个 CLI 字符串或把上游 `ARMS` 改成三项。

推荐新入口复用已有 host 的 boot/card、同一 robot、同一 ledger、同一 episode 输出和评分逻辑；只将对模型暴露的 action interface 换成显式原语。不要绕过 robot 直接调用 backend，否则会改变 ledger、参数校验、结束后动作保护等行为。

| Robot | 原语白名单候选 | 本地定义 |
|---|---|---|
| PSM | `state`, `move_to`, `move_to_both`, `set_gripper`, `home` | `repro/code_as_action/surrol_adapter.py:958,974,1082,1157,1191` |
| ECM | `state`, `move_to`, `roll_to`, `roll_by`, `look`, `image`, `cvc`, `track` | `repro/code_as_action/surrol_ecm_adapter.py:993,1006,1057,1096,1132,1152,1166,1199` |
| 公共终止 | `finish(status,summary)` | 沿用 `arms.py:203–219` 的 schema；最终成功仍取环境评分。 |

从**明确白名单**的公开方法签名与文档生成/校验 JSON schema，冻结生成文件/hash。例如 PSM `move_to` 必填 `xyz`、`gripper`，其余 `arm/target_yaw/target_pitch/tol/step_clip/max_steps` 保留相同默认值。不应自动导出任意 `getattr`、私有方法、reset 或 Python 执行工具。工具描述与代码 API 文档提供等量任务知识。返回值需可序列化；图片作为 `ArmResult.images` 交给原 runtime，避免只给一个模型无法读取的本地图片路径。

原 runtime 的 `NUDGE_TEXT`（67–70 行）提示调用 `python`，对逐原语工具不合适。可以在下一轮**双方都**使用 `tool_choice="required", nudges=0`，并记录这是对照实验配置；也可以单独设计无工具回复的统一结束协议。不要单边改变，也不要把该改动回填到当前 100 局。

图像策略应成为显式因素：严格接口消融先匹配双方图像可用性和 attach policy；另行报告论文式“工具每次动作后给图、代码按需给图”的设置。不能把两种因素一起改变后全部归因于 Python 组合能力。

## 3. 调用预算：必须先对齐计数对象

原论文 §3.4/附录 F 按 LLM calls 限额：一般 40，RoboCasa composite 100，另有两小时上限；primitive 数不受这个限额直接约束。§5.2 说明其 Astra 每回复写一 cell，cell 上限才与 LLM-call 上限重合。论文也允许工具批次，不能把“强制每回复一个原语”称为原论文规定。成功后调用也进入整局成本统计。[论文](https://arxiv.org/html/2610.01939v2)

本地源码存在需要注意的区别：

- `ArmToolkit._budget_left` 在 `arms.py:384–401` 约束执行的 code cells；`run_openai_agent(max_turns=...)` 的这个参数本身主要进入结果 metadata，不是 HTTP 请求上限。
- `openai_runtime.py:423` 的 `requests` 每次 HTTP 尝试都加一，包含失败与重试。它不能直接代表成功的模型推理回复数。
- 一条 assistant 回复可能含多个 tool calls；535–589 行会依次执行。`turns`、cells、primitive calls、LLM replies、HTTP attempts、env steps 必须分别记录。

无需修改上游 runtime 的候选实现：包装 `httpx_transport`，分别统计 HTTP attempts 与有效 `200 + choices` 回复；通过 `should_stop` 在有效回复数到 K 时停止下一轮。当前 pin 的 `should_stop` 只在外层循环（463）、chat/retry（415）和等待（388）检查，不在 535–589 的工具执行段检查，因此第 K 个回复里的工具仍会执行完，然后阻止 K+1。预算退出原因需要新入口显式记录为 `model_call_budget`，不要伪报 provider error 或成功。

原型必须用 mock 验证：K=1 的回复含两个工具时两个都执行、没有第二次模型请求；429/500 重试单列；无工具文本、finish、模型畸形输出、超时、成功后动作保护均可退出；预先固定是否把拒绝的 cell 和结束回复计入各计数器。不要仅给 primitive toolkit 一个 `max_turns=40` 就声称实现了与论文相同的模型调用预算。

正式对照建议先使用相同模型/采样参数、任务种子、仿真步数、wall clock、有效模型回复上限、可见知识、观测字段、原语实现和 episode 隔离；记录 token/缓存 token/推理 token 与完整失败。模型开销可按双方共同成功实例和全实例各报告一份。ActiveTrack 当前上游轨迹 `Trajectory(seed=None)` 不受同名 seed 保证，修复或保存轨迹后的配对应作为新协议，不能对当前历史结果作逐 seed 配对。

## 4. SurRoL 公开观测与额外适配层信息

“原生 PyRUA”首先涉及持久代码、原语组合、反馈和评估控制。RoboDojo 的视觉约束属于那个 benchmark；它不是所有 PyRUA 机器人必须纯视觉的通则。官方 [Adding a Robot](https://dagroup-pku.github.io/PyRUA-Lean/docs/robots/adding-a-robot/) 要求机器人接口以客户端观测和公开机器人/场景常量为依据。因此这里需要审计新增信息来源，而不是删除 SurRoL 原有 state observations。

| 信息 | 已核验来源 | 下一轮处理 |
|---|---|---|
| PSM 机器人位置/姿态、jaw | `resources/official_code/SurRoL/surrol/tasks/psm_env.py:138–145` | 保留。坐标系/EEF→tip 的公开 URDF 标定转换需要说明；不能因为适配器用了 FK 就一概判成泄漏。 |
| PSM object base、object link pose、目标 | 同文件 `147–178`；双臂 `406–445` 公开两 link 的位置/姿态 | 保留原公开分量及其确定性几何派生。优先解析最后一次 `reset/step` 返回的 obs，替换适配器对 `obj_id/get_link_pose/_get_obs` 的重复读取，避免接口无意扩大。 |
| `achieved_goal`, `desired_goal`, `goal_dist`, 预算进度 | 同上 GoalEnv 字段；距离为公开字段派生，步数为调度器信息 | 保留并说明表示方式。双臂/无物体任务应按本任务完整维度解码，不能统一截成三维后称完整公开观测。 |
| `success`、结束与截断 | `env.step` 的返回与 `info.is_success`；适配器 `surrol_adapter.py:623–635` | 保留显式成功反馈契约；ActiveTrack 的 survive/error 是适配评测定义，单独报告，不能虚构其原生成功标志。 |
| ECM target centroid、in_view、画外投影、wz | `ecm_static_track.py:56–80`；`ecm_active_track.py:90–106` 已公开这些值，包括画外投影 | 保留。适配器 `surrol_ecm_adapter.py:528–542` 可改成解析公开 obs；这些目标字段本身不是新增特权。 |
| `holding` / `grasp_constraint` | `surrol_adapter.py:674–680` 读取 `_contact_constraint`、`_activated`；经 599/877 行暴露 | 属于额外私有仿真状态。当前冻结基线如实标注；后续“public-obs”条件移除，或另设 privileged 条件。任何估计握持信号应明确是估计器，并由公开观测实现。 |
| `grasp_point` | `surrol_adapter.py:48–56,475–520`，包含手工抓取 offset、任务映射与在 seeds 0–39 上调过的 NeedleRegrasp 数值 | 这是 expert task guidance，即便其部分输入可由公开 obs 推导，也不等同原始传感观测。当前条件保留并披露；后续单独消融，不可声称无手工先验。 |
| `place_point` | `surrol_adapter.py:522–545`；NeedleRegrasp 535 行还读私有 `_activated`；其余含任务特定 goal/link 转换 | 将私有状态与公开几何派生分开。public-obs 条件不得隐含 private holder。任务特定放置提示作为 expert guidance 标注/消融。 |
| ECM `look().objects` 的 body ID 与所有对象 centroid | `surrol_ecm_adapter.py:556–576` 枚举分割 mask 所有 ID | 超出官方 target-only obs。public-obs 条件移除；保留则明确 segmentation-oracle 扩展，并在双方对称提供。 |
| RGB 图像 | ECM 公开相机渲染；PSM 当前未提供图像 | 可以按现有能力对称保留。增加 PSM 相机是可选扩展，不是当前机制复现必须新建的项目。 |

不能只改 `state()` 的一个字段：新增观测还可能经运动返回值、gripper 返回值、初始 task card、API 示例与知识卡进入模型。特别是 `Gripper.grasp_constraint` 和说明中的 `state().holding` 都需要随新契约一起检查。当前 PSM `_summary_dict`（1265–1275）只摘要步数、tip、goal distance、jaw、终止/截断；不要误称它本身返回全部抓取提示。

## 5. 原语能力与观测能力分开审计

`EcmRobot.track`（1199 行）调用手写闭环控制器（backend 695 行），可以一次消费大量仿真步数。它不因此自动属于 private observation；与论文使用冻结 VLA 原语类似，双方共享同一强原语是可报告的对照。但任务可能被一个宏动作完成，成功率很快到顶，难以检验代码接口贡献。

建议把 `track` 保留的现有条件与仅提供 `cvc`（1166 行）的低层原语条件分开。PSM 的 task-specific grasp/place hints 同样另作知识消融。先验证工具和 cells 对同一公开方法的相同参数产生相同动作/反馈，再比较接口，避免一边直接 backend、一边经 Robot wrapper 带来的不对等。

## 6. 按顺序验收

1. 当前 Astra 100 局完成，保存冻结协议、原始结果与失败；不在运行中更换 adapter。
2. 在隔离原型中完成 `PrimitiveToolkit`、schema、有效模型回复预算与退出测试；只调用合成工具或轻量 smoke，不抢占正式实验资源。
3. 下一轮先做 same-adapter 的 tools/cells 成对控制，名称明确标为 SurRoL 接口对照；它可以保留已披露的 expert/private 信息，用于隔离接口因素。
4. 再新增 public-obs 条件与 expert-guidance/track 消融；两个接口一起变化，并使用新的配置 ID、种子/轨迹与日志。公开状态观测可保留，纯视觉另列可选扩展。
5. 在基线稳定后才叠加反例修复/代码优化方法；所有搜索、候选筛选、验证回合进入开发预算，测试集不得进入技能库或 prompt。最终是否形成论文贡献由跨任务证据、消融和新颖性审查决定。

本文只定义调查结论和拟实施方案；工具基线成功率、public-obs 性能以及创新提升均待实测。
