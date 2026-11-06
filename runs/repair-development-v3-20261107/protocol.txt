# PyRUA–SurRoL 程序修复：开发可行性协议 v3

日期：2026-11-07。**本协议的 30 个生成名额及候选搜索尚未执行。** 本文定义三个任务、已知开发场景上的可行性实验；不报告修复收益、统计显著性或独立测试泛化。现有 paired/offline evaluator 保持不变，搜索启动前须将完整协议、实现、提示词和预算写入不可变 manifest。

首轮 bank 为 3 个开发任务 × seeds 0–39，固定源回放独立汇总为 **114/120**，见 [开发 bank](../results/offline-headroom-dev10-39-20261107/development-bank.json)。固定计划的 3 个失败已 **3/3 确认**，初态及 normalized ledger 逐条一致，额外 142 步、0 API；见 [确认报告](../results/offline-failure-confirmation-20261107/report.json)，plan SHA256 `c869ab903e5537c85b6a300e23a174599e118fd2b08b56f773cdb0daf4be6539`。该确认门槛已完成，不重复运行。[repair 实现](../repro/repair/) 包含候选表示、祖先链、静态检查、执行、反馈抽取、选择和调度；合成测试通过不等于搜索实验已完成。

**40–79 validation 提案已撤回，暂不指定替代区间。** 历史 NeedleRegrasp 专家记录明确覆盖 0–59；BC/HER 示范采集循环、产物和文档命令还强烈支持五任务曾采集 0–99。0–39 全部视为已知 development；1000–1099 仅是待核查、待冻结的最终测试提案。“未找到记录”不等于保证未使用。

## 0. v2 技术停机与 v3 重新启动

v2 已冻结并启动，但因静态检查器的词法作用域缺陷而技术停机。B2/B3 的不同 helper 复用了局部变量名 `result`，旧检查器按全局裸名字保存返回类型，误将合法的 Gripper/MovePair 字段按 Move 检查。第三次 B4 请求已经发出，因此完整收取响应后停止。原始三个请求、响应、两个拒绝和停机记录均保留于 [v2 原始运行](../runs/repair-development-v2-20261107/)，独立 [v2 报告](../results/repair-development-v2-20261107/report.md) 记录 **40,230 input + 15,300 output = 55,530 total tokens**；没有新候选物理评测。这是实现失败记录，不是方法效果或模型失败对照。

v3 是新目录、新 manifest、新实现身份和 **30 次全新生成**。全部方法从原始 P0 开始，沿用本协议后续章节中的 120 个开发场景、方法/预算/反馈/选择/gate 规则。不得将 v2 的代码、诊断、候选 hash、alpha-renaming 诊断变体或已消耗名额移入 v3；不得把旧三个请求并入某一条件的有效样本。v2 55,530 tokens 是项目额外开发成本，必须在研究总成本中单列，不能被 v3 自身账本掩盖。已冻结的原始基线与三次失败确认只核验并复用，不重复执行或替换失败。

新静态检查器为 `repair-static-v2`：按 Python 词法作用域和顺序赋值维护抽象来源，对 helper 参数、默认值、返回值、闭包、模块别名以及分支/循环合流进行有限分析。实现快照增加 `static_checker_version`，独立 episode 审计将实际 validation 版本绑定到该快照；历史快照缺此字段仅按旧 v1 解释。报告的数据格式 schema 仍可为 v1/v2；格式版本不代表检查器版本。v2 的原始严格审计须使用 Git `2652a6a6ec16dfad617a6a8ab716e0b2038c0a48` 中的冻结旧审计实现，不能以新源码身份重写旧证据。

这次修订也收紧并明示有限静态分析的兼容边界：类、装饰器函数、async/await、yield/yield-from、延迟求值的 generator expression、含 finally 的 try、已知 helper 的直接/间接递归、comprehension 内赋值表达式、不能静态解析的参数展开以及未支持的语句类别（如 match/TryStar/async with/async for）会被拒绝。普通函数/lambda、默认值、闭包、顺序重赋值、list/set/dict comprehension、普通 try/except 和常见控制流可用；分析限制为 100,000 抽象操作与每个循环最多 32 次合流。外部库回调和变异语义未得到完整建模，不能称 Python 安全证明。精确限制由冻结 `STATIC_CHECK_LIMITATIONS` 保存，并新增至 **所有方法相同的 model-visible static contract**，不添加机器人操作策略。

因此 v3 相对 v2 既修复作用域/来源处理，也增加共同提示中的限制说明；不能把两轮按相同 prompt 直接合并。原始 runtime/sandbox、Robot 原语、环境、成功判据、观测权限和 P0 不变。冻结前必须通过静态正确/错误来源回归用例、独立审计版本绑定用例、全 repair 测试以及真实 120+3 份原始证据/15 个首轮 prompt 的只读检查。历史 B2/B3/B4 原始响应只用于无执行的检查器回归诊断，不进入新模型输入、候选选择或物理评测。

最后的纯静态回归中，v2 B2/B3 原始代码通过新检查器，证实作用域误拒已修复；v2 B4 含 generator expression，会被 v3 新声明的兼容限制拒绝。这不推翻 B4 在旧检查器下的有效候选记录，也不应标成旧模型的 API 错误。该差异正是要求新 prompt、新 manifest 和全新候选、不能混合两轮结果的原因之一。

本轮仍仅为三个任务、一次搜索重复的开发可行性实验；v3 成功结束不等于独立测试泛化、完整原论文复现或 A 会论文贡献已成立。

另从 Git `2652a6a` 完整归档和其中的旧 reporter/auditor 重新核算了 v2。[归档核验](../results/repair-development-v2-20261107/archive-verification.json) 确认结果、成本、hash 及其它报告字段逐项一致；752 条预期停机/缺失记录中，149 条缺失文件诊断含宿主绝对路径，替换归档根路径后也一致。因此是内容一致的迁移核验，不宣称含路径的整份 JSON 字节相同；没有新模型或模拟器调用。

## 1. 起点和贡献边界

本地 PyRUA-Lean 固定 revision 为 `20dbb21e823030077ff4ddd4463cb91e36277515`。以下是此次直接读取的一手源码/文档，不是对尚未发布优化器的推测：

| 来源 | 上游已经做了什么 | 对本项目的约束 |
|---|---|---|
| [RSI README](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/integrations/xpolicylab/PyRUA_RSI/README.md#L5)，尤其第 53–67 行 | RoboDojo 每任务一个固定程序；开发时 agent 在模拟器中运行候选并保留解决更多 episode 的版本；评测时无语言模型，仍有 SAM3 | “PyRUA + 离线代码优化”“评测零 LLM”“每任务技能文件”本身不是新贡献 |
| [offline_programs.py](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/integrations/xpolicylab/PyRUA_RSI/offline_programs.py#L39) | 回环 HTTP endpoint：首回复返回任务整段 `python`，之后返回 `finish(status=success)`；仍走原生 runtime/sandbox | `finish` 文本不证明环境成功；本仓库内存 transport 回放多条完整 assistant 响应，只是不同的固定程序移植基线 |
| [model.py](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/integrations/xpolicylab/PyRUA_RSI/model.py#L160) | 使用既有 `play_episode`、Robot 原语和官方客户端判分 | 保持执行语义和 evaluator；不把优化器写进原语或改成功条件 |
| [deposit_coin.py](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/integrations/xpolicylab/PyRUA_RSI/programs/deposit_coin.py#L1)，第 831、1022、1146 行 | 已有多轮修改记录、失败后的再抓取/修复，以及仅供开发的强制掉落探针 | “日志→反思→重试/修复”不是充分新颖性；代码注释是实现线索，不是独立消融证据 |
| [sweep_blocks.py](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/integrations/xpolicylab/PyRUA_RSI/programs/sweep_blocks.py#L1) | 包含多轮失败修复和基于新旧估计质量的接纳检查；当前文件头还标注一个版本 prepared/not evaluated | 不能假定目录中每个最新版本均产生了结果页数字 |
| [官方 RSI 结果说明](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/integrations/xpolicylab/evaluation/robodojo_summary_rsi.md#L3) | 作者明确区分开发用 seed 0 与另一个评测 seed 2 | 应区分开发、选择与最终评测，不照抄 RoboDojo seed 编号到 SurRoL 后声称同样泛化 |

在本次 pinned 目录中找到了固定策略、evaluation adapter、结果表和版本注释；没有找到可独立运行并完整记录候选生成/测试选择/预算的通用 RSI 搜索调度器。仓库 README 第 38–44 行仍将细节技术报告列为 forthcoming。因此，本项目只能称“受 PyRUA-RSI 启发的 SurRoL 移植/对照”，不能声称精确复现作者优化过程，也不能从缺少调度器推断作者没做反例选择。

本轮待检验命题限定为：**同任务、同观测/动作接口与同搜索预算上限下，结构化公开执行证据和反例测试选择能否提高修复的开发样本效率，并降低同任务其它场景上的退化。** 普通 reflection、技能记忆、固定程序复用不单列为创新。独立 task policy 没有共享参数或共享技能更新，因此本轮只能说“同任务跨场景回归/泛化”，不能说跨任务迁移。

## 2. 不可变起点与源策略格式

固定源为 [完整源 bundle](../results/offline-source-20261107/fixed-cells-seed0.json)，bundle SHA256：

```text
2b2661b7cb750cfd1d7b82ab6d4084c9b3f67d1c0cf291ff002aafedb06811e8
```

其源 paired manifest 为 `41f599667fcfba98f925cf90ca60de869fc78d68183cdfaa3a1689770de9c664`。全部 10 个任务各自唯一 cells/seed-0 attempt 均已冻结，无成功筛选；该轮恰好均成功不改变选择规则。[source-0 回放报告](../results/offline-fixed-source0-20261107/report.json) 已独立审计 10/10，只有“原场景回放一致”的含义。

源程序不是纯粹数值动作回放：10 个任务均调用 live `robo.state()`；MisOrient 用当局探针返回值计算校准目标；多个搬运任务保存初始 grasp/place 后按固定步骤执行；双臂任务多次刷新 state，但通常没有依据抓持结果改变后续 assistant 序列。BiPegTransfer 同时使用 live state 与绝对控制常量（如 `z=3.725`）；不能仅凭常量就断言它在记忆 seed 0。源程序静态结构只说明可能的修复面，不证明任何失败原因。

**可编辑面：** 新实验目录下每 task 的候选 `policy.json` 内 Python code 字符串和其执行顺序；允许任务内 helper、参数、状态查询、条件分支、循环和异常处理。候选仍是有序 assistant/tool-call 序列，使用原生 `python` 和最终 `finish`，最多 16 个非 finish 代码调用；不偷偷将历史多 cell 序列拼成单个脚本。B2–A1 使用相同 schema/编辑面。源 bundle 永不覆盖，每个候选保存父策略 hash、完整序列 hash 和 diff。

**不可编辑面：** 上游 runtime/sandbox、Robot adapter、知识、环境资产、观测权限、成功阈值、horizon、ActiveTrack pin、执行/审计程序、split、方法预算；禁止 reset、新开环境、私有 backend/contact 查询、读 host 诊断或外部数据、网络请求和对 seed/case ID 的条件分支。候选只可访问冻结的公开 `robo` API 和原生白名单模块。task 专用 helper 不跨任务共享；人为提供修复代码须成为单列人工基线并记录工时，不能混进 agent 条件。

完整 P0 policy 对象只供主机 hash/来源审计；**不把 bundle、source_audit、host diagnostics 或完整宿主元数据塞进优化 prompt**。模型输入中的父策略仅为完整 assistant 代码/顺序/finish。共享 API/knowledge 从经 SHA 审计的源 prompt 提取，移除旧在线执行预算与接口段；任务卡只保留 robot/task/variant/instruction/objects/action-space/world-scale/arms/success/horizon 等静态白名单，不含源 seed 或初态 pose。schema/task/source/parent 身份由主机固定注入，不要求模型重新抄写审计元数据。候选祖先链能证明来源关系，不证明该父代已通过本协议 gate；后者需单独的验收记录。静态检查是可审计限制，不是完备安全证明。

最终 `finish.status/summary` 可声明自己的判断，但**唯一评分来自当前 backend**。若代码仍沿用源 finish 文本而新场景失败，计失败。与当前基线相同，9 个任务为 50 步，ActiveTrack 为 500 步；后者成功必须完成全部 horizon 且目标未丢失。

## 3. Seed 使用核查与待冻结划分

种子核查同时检查了现有结果、调用参数、tracked 历史与指定相关机器人工作副本。初版只扫描数值型 JSON seed 字段，遗漏了文档区间声明与采集循环的隐含范围；不能据此声称 40–79 未使用。后续确认历史 NeedleRegrasp 专家覆盖 0–59，而 BC/HER 的 `seed0+episode` 采集逻辑与 100-episode 命令强烈支持五任务曾使用 0–99；后者缺完整原始 argv，因此区分为强证据而非每局直接日志。`train_sac_her.py` 的 evaluate 默认值为 10000，不是 1000。对于 1000–1099，在已检查范围未找到真实 SurRoL case 运行记录，但这不证明全局从未使用。

旧 [roadmap](roadmap.md)、[任务知识](../repro/code_as_action/knowledge/surrol_track.md) 与 [adapter](../repro/code_as_action/surrol_adapter.py) 记载专家/控制器开发用过 0–39。因此**整个 0–39 都视为已知 development**，不能因某些历史原始 JSON 缺失就重新称未见。单元测试中拒绝 seed 1000 的合成测试不属于真实机器人 rollout。

| 区间 | 提议角色 | 允许用途 | 不能做什么 |
|---|---|---|---|
| 0–39 | 开发/搜索 | 观察失败、候选生成、诊断、回归 gate、预算曲线；seed 0 另标源场景 | 不能作为最终 held-out 证据 |
| 40–79 | **validation 提案已撤回** | 保留历史开发/示范暴露记录，不纳入本轮执行范围 | 不得再标作未见 validation；替代区间尚未指定 |
| 1000–1099 | 待冻结最终 test | 最终方法/配置/候选选择规则冻结后，独立统一评估一次 | 开发 agent 不得先 reset/render/probe；失败后不得修方法并沿用同一 test 标签 |

本轮固定使用已知开发区间 0–39；validation 替代区间与最终 test 尚未冻结。后续评测需在访问前固定具体 case 列表、任务、外生轨迹、运行次数与哈希。seed 新颖性仅表示场景划分，不等于任务新颖性。

## 4. 方法矩阵与可识别的比较目标

B0 是固定源回放锚点，不调用优化器。另有 5 个优化条件；每 task 每轮只产生一个候选，不用多代理投票或隐含 best-of-many。

| 条件 | 生成输入与可见反馈 | 候选父版本 | 开发测试选择 | 接纳 |
|---|---|---|---|---|
| **B2 等预算独立重试** | 相同任务/API/知识与固定 P0；每次全新上下文，不看历次失败、reflection 或其它候选 | 生成父版本始终 P0；主机另维护该条件的 incumbent 用于验收 | 共用 R/anchor 规则，probes 按 F | 共用 gate **公式**，对该轮自己的 7 个 case 计算 |
| **B3 摘要反馈修复** | 当前代码 + 规范化摘要：verdict/终态、步数、最后实际打印的 goal error 及其 step、异常类别、首个公开失败签名；一次回复同时给诊断与代码 | 当前已接纳 incumbent | 共用 R/anchor 规则，probes 按 F | 同公式 |
| **B4 更丰富 trace 修复** | 当前代码 + B3 摘要 + 逐原语公开调用 trace；不增加私有感知 | 当前 incumbent | 共用 R/anchor 规则，probes 按 F | 同公式 |
| **C1 同数量随机测试** | 与 B4 完全相同 | 当前 incumbent | 随机抽取相同数量 probes，PRNG 状态预声明 | 同 gate |
| **A1 反例选择 + 回归验收** | 与 B4 完全相同 | 当前 incumbent | 下述确定性反例/多样性选择 | 同 gate |

**本轮 estimand 是相同资源上限下，完整“选测试 → 获得反馈 → 生成 → 在所选集合验收”流程的开发效果。** 所有条件共享 R 的数值集合和 gate 公式，但 probes/anchor 会随各自 incumbent 分化，**并不共享完整验收证据集**。A1–C1/B4 同时改变反馈的取样分布与候选接纳的证据集合，不能缩写为“共同证据下纯反例选择的因果效果”。若要单独识别 selector 或 gate，后续需另冻结共同 acceptance set 或 A1-no-regression 对照及其预算。

B3–B4 是**较少信息的摘要 vs 更丰富的执行 trace**，不称纯格式/结构化表示消融；要识别格式，需另做相同字段的文字/结构编码对照。B3–B2 同时改变父版本、历史使用和反馈，不是纯自然语言反思实验。第一轮不加入技能库/检索，也不声称跨任务迁移。

优化器每个计划名额只有一个请求，固定请求 `gpt-6-astra`、high、8192 输出上限；要求恰好一次 `submit_candidate` 工具调用，参数**严格为 `{diagnosis,cells,finish}`**，没有其它字段或嵌套 candidate。主机注入 schema/task/source_bundle_sha256/parent_policy_sha256 后，内部 candidate 严格沿用已冻结格式；diagnosis 单独保存。该生成工具只提交 JSON，不直接执行机器人。B3 的反思不额外调用模型，A1 选择器不用模型。B4/C1/A1 的 prompt 模板字节一致，只因所选公开案例包不同而变，不额外告知方法名、选择排名或隐藏结果。实际返回 model 与必需 usage 必须留证；缺失/不一致立即停止 campaign，保留原尝试。HTTP 自动 retry=0，每请求显式 900 秒操作超时、930 秒独立进程外层硬截止；网络错误不免费补生成，外层杀进程且缺完整结果按 unknown 技术停止而非安全可重试。

## 5. 公开证据抽取、摘要与 trace 合同

所有条件保持当前 `legacy-exact-state-with-task-expert-knowledge`；这是明确声明的信息条件，不是纯视觉。现有 adapter 暴露的 holding/抓放点等仍属于共享历史条件，不能在某一方法中新增私有接触信息。

- B3 固定模板为：环境 verdict、native status、已用/剩余步数、最后一个**实际打印且可唯一绑定的** goal_dist 及其公开 step（没有则 unknown）、异常类别、结束 cell、下节 primary signature。除签名规定的文字标签外，不附逐原语坐标或事后物理解释，不用 LLM 总结。
- B4/C1/A1 给相同摘要，再给 `cell_id → primitive_index/name/arguments → public return → step_before/after → exception/terminal`。只能抽取已存在的公开证据：`calls.jsonl` 的公开原语名称/参数/summary，以及 native `messages.json`/tool turn **实际输出**的 State/Move 等数据。ledger 的 `view_env_state.summary` 通常只有 step/terminated/truncated，**不能当作完整 State**。若同一事件有两份已记录公共输出，按调用/step/arm 唯一对应；无法唯一对应就保留原文引用并将结构字段标 unknown。
- 不读取 `host_diagnostics`、保存场景 JSON、私有 `_obs`、contacts、constraint IDs、oracle action、未来轨迹；host 初态 hash 只给配对审计使用，不给优化器/选择器。没有打印的 `holding/object_pos/yaw/world_scale` 不从主机补齐，也不为了更全反馈插入额外 `state()` 或其它原语。**缺失信息本身允许公开报告 unknown。**
- 抽取器只解析白名单数据结构/键和有限数值/布尔/tuple；若输出是 Python dataclass repr，用语法树识别白名单构造形式并按受限字面量读取，禁止 eval、执行 repr 或靠模型推断缺值。repr 字段保存原文件 hash、消息索引及字符串区间；ledger 字段关联原文件 hash、行号与 call 索引。截断、非有限数、冲突/解析失败均 unknown。抽取器版本和 fixture 单测随启动 manifest 冻结。
- case 的稳定 opaque ID、整数 seed 映射、case rank、来源 hash/路径及费用只保留在主机审计 envelope；模型的 `model_payload` 不含这些字段或方法标签，只含按固定 case rank 升序排列的七项公共 case 材料。选取过程和 `model_case_order` 另行保存；输入列表置换不改变模型内容顺序。B4/C1/A1 在相同 case 材料下的 model_payload 字节完全相同。不能保证 agent 不会记忆公开坐标，所以开发成绩不能冒充隔离场景泛化。
- 第一轮只给文本反馈，不将已有 RGB 图像额外附给优化器；所有条件相同。候选自身的公开 image/show 权限仍由不变 runtime 决定。图像推理修复是未来另一个条件。

窗口规则：失败 case 取下节 primary signature 的 event 前后各 3 个原语，加最后 2 个原语，去重后按原顺序；签名仅有终局事件或 unknown 则取最后 7 个。成功 case 取最后 2 个。附属于这些原语的完整公共输出才可进入窗口；原始没有输出的完整状态不会被补齐。保留摘要、事件来源、删减范围和 truncation flag。输入容量不足时的字节序列化/事件删除顺序见第 7 节，必须在首候选前冻结；**4000 字符不再被当作 token 上限或精确等价量**。

### 已知开发反例：PegTransfer seed 1

来自既有 `runs/offline-fixed-dev1-9-20261107/PegTransfer_s1`；该 90 局现已有独立完整报告，本文仍以其为唯一汇总依据。公开 state 在 step 34 为 `holding=True`；代码刷新 live `place_point` 后，以固定 `max_steps=9` 运输，step 43 返回 `reached=False`、`final_dist=0.09203` world units；随后仅以 `if not robo.done` 为条件执行释放 6 步，到 step 49 仍 `success=False`，余 1 步，却继续重放源 `finish(status=success)`。这些是公开返回/ledger 证据，不需读取私有 contacts。

这是“运输阶段预算不足或运输尚未到位，后续仍释放”的诊断入口，**不是固定目标 xyz 被写死的证据**：源代码确实重新读取了 live place_point。与 BiPeg seed 4 的早期抓取未带动物体现象应分别建签名；后者的物理接触原因仍未被实验确定。B3 可获得模板摘要“运输未到位后释放，49/50 步失败”；B4/C1/A1 可获得对应 `move_to → reached/error/step → set_gripper` 的结构窗口。

只补 `reached` guard 可能仅让程序停止释放，依然不能成功；合理候选还需在相同 50-step 总预算内重分配前段/运输/释放预算，或提出可验证的恢复策略。这个案例是已知开发反馈，不是已验证修复；不能将人工针对 seed 1 的修改记作 agent 改进。所有候选生成和验证成本都计入本协议。

## 6. 一轮的测试集合、选择规则和接纳

### 6.1 数据键、bank 和严格时间顺序

第一轮 bank 固定为每 task 的 **0–39**，共 3×40=120 个 B0 bootstrap slots；这是已知开发。host 可保留同一公开 bootstrap bank，但不同方法给模型的反馈按第 4 节受限。公共初态特征只从这批**既有、模型可见**记录中抽取并冻结，后续不会为补特征插入 state query。

所有执行结果按 `(task, policy_sha256, case_id, evaluator_identity, observation_contract, initial/trajectory_identity)` 归档。P0 的 policy hash 是完整 bundle policy 对象 digest；新候选用 candidate_sha256。仅同一键的独立有效记录可标 success/failure；其它 incumbent 的同场景结果不能沿用成“当前失败”，未执行组合标 unknown。文件重命名或候选代码相同但 parent hash 不同不自动认定同一策略身份。

每个 `(task, method, round)` 严格按以下顺序，不交换生成与测试阶段：

1. 固定当前 incumbent hash，快照其**此前已计费、同 hash**记录；在候选尚未生成时，依下节规则选定 7 个 case。把 bank/ranking/R/anchor/probes/选中顺序与 snapshot hash 写成不可变 selection artifact。
2. 取得这 7 个 case 的 incumbent 反馈：按 case rank 递增，在独立进程中执行缺失项；已有完全匹配、独立审计有效产物按第 7 节复用。仍占 **7 logical parent slots**。不因新发现失败而替换选中集合，也不在此阶段额外扫 bank。
3. 七项 parent 证据完整且通过配对/身份审计后才生成 feedback package。B3/B4/C1/A1 只看其本轮规定材料；B2 主机同样取得七项但**不将它们、incumbent 代码或成绩给模型**，模型仍只看 P0。调用一次模型，生成一个候选。
4. 无动作静态检查与祖先链校验。B2 candidate.parent 绑定 P0；其它条件绑定当前 incumbent。生成 lineage 与 host 的“拿哪个 incumbent 验收”是不同字段，不伪造 B2 祖先关系。格式/静态失败占该生成名额，保留已付 parent 成本，7 candidate slots 标 `invalid_candidate_not_dispatched`，不补生成或转赠预算。
5. 有效候选在步骤 1 的**同一七场景**测试（每局新进程，顺序同 parent），不加减场景；取得 **7 logical candidate slots** 后独立审计并按 gate 验收。没有全部证据不接纳。
6. 通过则更新 incumbent；不通过保留旧版本。仅下一轮可利用本轮结果；不得回改已经固定的 probes、prompt 或门槛。

反馈依赖决定 parent 必须在 candidate 生成前，不能宣称 parent/candidate 次序完全平衡。为减少跨方法时间漂移，任务顺序固定 `[BiPegTransfer, NeedleRegrasp, PegTransfer]`，方法基序 `[B2,B3,B4,C1,A1]`；round 从 0 开始，每个 task index `t` 将方法基序左旋 `(t+round) mod 5`，完成 round 0 全部 15 个名额后才进 round 1。此序列写入 manifest；它不消除全部 provider 时间效应。

### 6.2 R、anchor、数量与固定/随机对照

`R={0,1,2,3}` 是主机上的 seed 集合，提示不含 seed/rank/opaque ID。anchor 为当前 incumbent 已有有效失败记录中 case rank 最小者；若没有同 hash 已知失败，选 rank 最小的 bank case（0），标 `no_known_failure`。**不是沿用 P0 在其它 hash 下的失败。** `S=R∪{anchor}` 去重后令 `b=7-|S|`：anchor 在 R 时 **b=3**，否则 **b=2**。从 bank\S 逐个选择 b 项，保证最终恰好 7 个不同 case，不固定叫“2 个 probes”。

- **F（B2/B3/B4）**：round `r∈{0,1}` 的固定全 bank 排列为 `[7r,7r+1,…,39,0,…,7r-1]`；依次跳过 S，取前 b 个。只有 probes 的规则固定；共用的 anchor 规则仍可能随各自 incumbent 变化。
- **C1**：每个 task index `t`、search replicate `q=0`、round `r`，使用 `random.Random(20261107+1000*q+100*t+r)` 对 `[0,…,39]` 作一次 shuffle。所有 3×2 完整排列在首候选前生成、写入并 hash；冻结 Python 版本和排列本身，运行时验证固定排列，不作新随机重采样。依排列跳过 S 取前 b 个。这是相同数量的无放回随机排序对照，不按成功率重新抽排列。
- **A1**：按 6.3–6.4 的确定规则逐个填满 b 项。选取时只使用 selection artifact 固定时已存在的同 incumbent hash 结果，以及冻结公开初态特征。不读取当轮尚未取得的 parent 测试结果，更不读取新 candidate 结果。

### 6.3 公开失败签名（版本 repair-public-signature-v2）

只对 `environment_success=False` 且审计有效的策略终态生成失败签名；`environment_success=True` 即 success，即使某个 Move.reached=False 也不标任务失败。基础设施错误/unknown 不进入“可修复失败”池。所有字段来自第 5 节；一个条件所需字段缺失则该条件为 unknown，不能当 false。

可定位的事件签名如下；`arm` 用已记录参数，未知为 `unknown`。primary signature 先按最早 ledger event index 排序，同 event 按本表从上到下；只有 ledger 明确记录的异常具有原语位置。cell 级异常不能用最后一条已打印调用推算位置，应保留为 unlocated fallback。签名本体为 `(kind, arm)`；不是物理因果解释。

| kind | 触发条件与事件位置 |
|---|---|
| `post_lift_not_holding` | 同臂上一条 stateful command 是 `set_gripper(close=True)`；后续 Move 公开完整返回 `reached=True`，`final_xyz.z-start_xyz.z ≥ 0.01*world_scale`；Move 结束同 step/arm 的已打印 State 为 holding=False；已打印 object.z 与 close 前最后一个已打印值相比上升不超过 `0.002*world_scale`。world_scale 必须为已有有限正值；缺任一项不触发。位置为该 lift Move |
| `move_unreached_then_release` | 某 Move 公开 reached=False，terminated=False、truncated=False；同臂下一条 stateful command 是 `set_gripper(close=False)`（中间只读查询允许）。位置为该 Move，release 索引也保存。此标签不假定这是运输、交接还是避让 |
| `move_unreached` | Move reached=False、terminated=False、truncated=False，尚无更具体同事件标签；位置为该 Move |
| `policy_exception` | 已审计为策略终态且公共 ledger 明确记录原语异常位置；只记 exception class，不用模型猜根因。cell 输出只有异常而没有完整唯一调用区间时，不能用最后已打印调用插值定位，应进入 unlocated fallback |

若没有可定位签名，按固定优先级选终局 fallback：`horizon_failure`（env_steps 等于 native horizon 且失败）→`wall_timeout_failure`（native timeout 且失败）→`policy_exception_unlocated`→`false_success_finish`（native finish 声称 success 而 backend false）→`other_failure`。所有 fallback 的 event 视为终局。保留完整签名集合用于审计，但选择器只用 primary `(kind,arm)`，不把“拥有更多标签”作为额外采样优先级。

这里特意没有“close 的 grasp_constraint=False 即抓取失败”规则：既有 PegTransfer_s1 close 为 false 后仍抬起；BiPeg_s4 的 post-lift holding/object.z 才支持更早阶段未实现。即使静态签名识别正确，也不说明 guard 必能修复。

### 6.4 A1 的特征、距离和精确选择顺序

首轮只定义三个 PSM 任务，不假装已经定义未来 ECM 扩展。每臂取 **step=0、首次 stateful command 前、实际打印**的第一份完整 State；同臂缺失或冲突则该臂相关项 unknown。只有臂 0 的打印就不补臂 1。公开 world_scale 必须有限且大于 0。

每臂最多 7 个 feature blocks：三维 `(grasp_point-tip_pos)/(0.10*world_scale)`、三维 `(place_point-tip_pos)/(0.10*world_scale)`，各标量 clip 到 [-1,1]；以及 `object_yaw` 的圆周 block。None/缺失维度为 unknown，不补零，不用目标动作坐标代替初态。yaw 用 `θ mod 2π`，以 `(sinθ,cosθ)` 表示，避免 -π/π 不连续；本轮**不额外假定 π 旋转等价**。

两个 case 只比较双方都有的 blocks：线性 block 距离为 `(x-y)^2/4`，yaw block 距离为 `(1-cos(θx-θy))/2`，都在 [0,1]。至少有 3 个共同 blocks 才定义 pair distance，取其平均，否则 unknown；同时保存有效 block 数。距离排序值按 Python `round(value,12)` 冻结，非有限值 unknown。它是公开初态覆盖启发式，部分维度缺失会限制解释，不声称等于真实难度。

填充每个 probe 时都更新已选 S，但**不执行新 case**：

1. 若 bank\S 中存在当前 incumbent 的已知失败，且其 primary signature 尚未出现在 S 中同 hash 的已知失败里，先从这些 case 选一个。排序依次为：该签名在当前 bank 的同 hash 已知失败中频数升序、上述 kind 固定表顺序（fallback 接在后）、arm（0、1、unknown）、case rank 升序。即优先补当前未覆盖且较稀少的签名；unknown case 不是失败。
2. 否则对余下 case 计算 `novelty(c)=min(distance(c,s))`，只纳入与 S 中可比较的 s。选择 novelty 最大者；相同到 12 位时以 case rank 最小者优先。没有任何可比较 pair 的 case 暂不参与此排序，不能因全缺失获得无穷大“新颖性”。
3. 若所有余项均不可比较，则以 case rank 升序取一项并记 `feature_unknown_fallback`。重复直到 |S|=7。

因此 v2 不再含有未定义的“既最远、又优先失败邻域”混合目标，不用未知 case 的结果推断边界。selection artifact 保存每步候选池、频数/covered signatures、可比较 block 数、量化距离和 tie-break。若以后改为局部失败邻域、学习风险模型或生成探针，需另立条件/预算，不能看本轮结果后替换此规则。

### 6.5 统一 gate 公式，方法各自的证据集合

每轮对自己的 S 计算：7 个 parent 与 7 个 candidate slots 都有独立有效证据、相同 case 初态/外生轨迹及不变 evaluator；R 上所有 parent-success 必须仍 success；S 上 candidate 成功总数必须严格大于 parent，且至少有一项 failure→success。超 horizon、静态/运行访问违规、配对不一致或缺证据均不接纳；仅 finish 自述不影响分数。符合全部条件才更新 incumbent。

这只保证有限 R 的当前样本回归约束，不保证其它开发场景无退化。B2 也是拿自己的 incumbent 作比较，但生成 parent 固定 P0。拒绝候选、全部费用和原始结果保留；不能替换源或补跑至成功。同任务 policy 独立更新称“同任务跨场景回归”，不称跨任务经验迁移。

## 7. 第一轮规模与公平预算

**首轮选择 3 个任务：BiPegTransfer、NeedleRegrasp、PegTransfer，属于开发结果知情的选择。** 我们已经看过 PegTransfer_s1、BiPegTransfer_s4 失败和历史双臂结果；不能写成数据盲 preselection。NeedleRegrasp 是同类双臂对照，不因未来 0–39 成功/失败再替换任务。所选任务的结果不能代表全部 10 任务收益；后续扩大仍需覆盖天花板任务。BiPeg 的历史专家也失败，不预设存在简单修复或按 seed 写特判。

| 项目 | 首轮上限/定义 |
|---|---|
| 优化条件 | B2、B3、B4、C1、A1 共 5 条；另报 B0 |
| 独立搜索 replicate | 1，仅验证可行性，不估计搜索方差 |
| 候选轮数 | 每 task/condition 2 轮 × 3 task × 5 condition = **30 个计划生成名额**；格式无效也消费名额，不以“有效候选”不足为由补足 |
| 模型请求 | 每名额 1 次 HTTP、retry=0、900 秒 HTTP 操作超时/930 秒外层硬截止；最多 30 attempts/30 返回回复，valid replies 与 valid candidates 分开计数；high、8192 输出请求上限 |
| 输入容量 | **最终 HTTP request body UTF8 bytes ≤128000**，包含全部 messages/tools/schema/model/generation 参数；不含凭证 HTTP headers。字节是精确计量，不是字符数或 token 数 |
| 响应容量 | 所有生成分支统一 **MAX_RESPONSE_BYTES=16777216（16 MiB）**；传输边读边计数，超限即 transport_error/usage unknown，记录已收字节数/前缀 hash，不截断后当作完整 JSON 解析；这也不是 token 上限 |
| 分支回复限制 | 每 task/condition 最多 2 个生成名额/HTTP attempts、最多 2 个有效回复；请求 max_tokens=8192。实际 provider token 全量计费，不设未经确认编码器的输入 token 硬 cap，不宣称实际 token 等量 |
| 搜索模拟 | 每名额先 7 parent slots 后至多 7 candidate slots；30×14 = **420 logical slots** 上限 |
| 共同 bootstrap | B0 × 3 task × seeds 0–39 = **120 logical slots**；包括既有 0–9 与另行扩展的 10–39，匹配产物可复用 |
| 最终开发审计 | 每个 task 的固定 B0+5 个最终 incumbent × 3 task × seeds 0–39 = **720 logical slots**；finalist 固定后统一计算，不反馈进本轮编辑 |
| 首轮基准计划 | **120+420+720=1260 logical rollout slots**，上界 63000 个 50-step 动作 slots；不是声称实际已执行 1260 局 |
| B0 重复性确认 | 按第 8 节确定规则至多 **3 个额外真实 repeat slots（全 campaign 总共）**，不能缓存替代；总上限 **1263 logical slots / 63150 动作 slots** |
| 每次离线执行 | 120 秒内层预算，外层再加 30 秒；与已冻结回放基线相同；每次独立进程 |

**本地 tokenizer 未确认，因此首轮不用它作硬输入 token cap，也无需为它安装新环境。** 第 5 节先形成语义窗口，按冻结 JSON 序列化（UTF8、ensure_ascii=False、sort_keys=True、紧凑 separators、allow_nan=False）进行**每 case 独立 4000 Unicode 字符**裁剪；字符不是 token，也不是 UTF8 byte。摘要、primary event 和最后两个原语保留，额外窗口按“距离 primary 越远先删、同距较早事件先删”整事件删除，不裁开 tuple/JSON 字段；没有 primary 时以最后原语为中心。必需材料仍超 4000 字符则 feedback_preflight_blocked。记录每 case 的选择窗口、删除原语、最终字符/byte 数和 truncation flag。随后 prompt 组件构造实际发送的完整 HTTP body，仅检查 ≤128000 UTF8 bytes；**不作第二层删例/裁剪或缩减 API、父代码、schema**，超限为 input_preflight_blocked，停止分支并保留计划。两个容量规则均在首候选前冻结。

收到响应后，以 provider 实际 usage 为硬账本，**不以估算器代填**：保存 input、cached input、output、reasoning、total 和原 HTTP body hash。cached input 是 input 子集，reasoning 依 provider 字段单列，不能重复相加；未知可选明细记 null，不伪造 0。无效 schema/候选仍记录真实 usage 并消耗名额，错误响应也保留已知费用。请求输出上限和 actual usage 并列报告；若 provider 不遵守请求参数要标协议异常，不能删除超额费用后继续称合格。

本轮“等预算”精确含义是相同生成次数、request byte 容量、输出请求上限、logical rollout 和动作上限；**并不声称实际 input/total tokens 或美元成本相同**。摘要与 trace 长度不同，必须同时画实际累计 provider tokens/rollouts 下的收益曲线。无效格式、被拒候选、失败和被阻止的计划名额均保留，未用额度不挪作额外采样。返回 model/必需 usage 缺失或不匹配触发 campaign integrity stop；provider model 仅是响应声明，不证明内部引擎。

不自动 retry。固定生成失败处理如下，不能因本轮返回结果改变规则：

| 生成结果 | 名额/费用与后续 |
|---|---|
| transport exception/网络截止、HTTP 429 或 5xx | 保存原错误/可得原响应，消费该生成 slot，保留 incumbent；不补请求，不派发 candidate slots。仅按原计划进入未来的下一个 slot。没有返回的 usage/费用标 unknown，不能画成 0；含此类未核清费用的分支不作完整 token 效率结论 |
| HTTP 401/403/404 | 保存响应与已知/未知费用，消费 slot；视为配置错误停止 campaign，不能用下一 slot 测试修后的凭证/URL |
| HTTP 其它非 2xx（429 除外）或未支持的协议响应 | 保存证据并消费 slot；协议错误停止 campaign，不自动换 API/格式重发 |
| HTTP 2xx 有模型响应，但 model 错误或必需 usage 缺失/非法 | **integrity_stop 全 campaign**，保留原尝试，不继续调用或接纳 |
| model/usage 合格，但内容、工具数、candidate schema/静态校验无效 | 消费 slot、记录完整实际 token、拒绝候选、保留 incumbent；只继续既定下一 slot，无格式修复重试 |
| 有效 candidate | 按第 6 节执行同 7 个 case、计费并 gate，不因模型 finish 自评决定成败 |

当前生成组件 status 对应为 `valid_candidate`、`invalid_candidate`、`integrity_error`、`http_error`、`transport_error`、`request_rejected`、`generation_error`、`interrupted`。`http_error` 按上表 http_status 分流，`transport_error` 消费 slot 后仅进入未来既定 slot；`integrity_error`、`request_rejected`（如秘密进入请求）、`generation_error`、`interrupted` 均停止 campaign。组件发请求前校验直接拒绝、还没有 claim 时，由调度器将原计划 slot 标 `input_preflight_blocked`，不会虚构 HTTP attempt。状态映射和费用未知规则必须写入 manifest。

不把 HTTP 非 2xx 计为有效模型回复；当前组件只接受 HTTP 200 正常完成，其它 2xx 按未支持协议停止处理。实际执行的策略错误、超步数、native timeout 按终态与 backend success 分列（timeout 且 backend 已成功不得擅自改判失败）。错误 finish 文本不能覆盖 backend。未知进程/无终态不重跑、不移出分母；基础设施 continuation 需要另行冻结的新记录，原始计划保留。

产物复用按完整 policy/case/evaluator/观测/初态轨迹身份和独立审计有效性匹配，失败产物同样可复用；不能只缓存成功。eligible bootstrap artifacts 的完整列表在开跑前冻结；同一键存在多个既有有效记录时，引用已冻结计划的最早原始 attempt，不能按成功、步数或 token 挑选。repeat 另列而不覆盖原记录；发现同键结果冲突即停止复用与搜索，交重复性审查。bootstrap、parent 测试和最终审计允许引用匹配 artifact，**每个逻辑 slot 都写其实际 artifact hash/ref 和 reused=true/false**，一个执行产物不重复计物理模拟成本。已完成的 3 次重复确认均是真实额外执行，不是缓存引用，也不再次执行。新候选首次 case 执行不得以“代码看起来相似”复用 P0；只有完整 candidate hash 与身份匹配才允许缓存。若 B0=某条件最后未改变的 incumbent，720 final slots 仍保留条件分母，相同物理 artifact 可多处引用。

因此 1260 是计划 exposure/评估 slots，不是 1260 次独立采样，也不是新增模拟支出。报告 planned/dispatched/reused/not-dispatched/unknown、每条 artifact 的唯一真实执行数和真实 steps/wall time。若停止发生在中途，不把未完成 slots 宣称完整测试，也不将计划 slots 冒充失败 rollout；保留固定计划分母与完成率、已观察成功数并列。

source pilot 生成成本只计一次，selected cells 是 full pilot 的子集不可再相加；共有 bootstrap 与最多 3 repeats 单列一次，再给每方法相同的分摊口径。专属某方法的预探索不能列入公共开销。内存派发不是 LLM 调用；无可核验价目/账单则美元金额 null。成本表、复用政策和暂停/停止门槛必须在第一条优化请求前冻结，不能为有利方法事后改口径。

## 8. 明确的停止与扩展门槛

**先有 headroom 再优化：** 三个任务 B0/0–39 的 120 个 slots 必须全部有独立有效证据。若环境失败少于 3 个，或总成功率 ≥99%，不启动优化器，也不扩到其它 seed 来凑失败。当前 114/120、6 个失败满足这一门槛；0–39 的原始 attempts 固定，不因后续方法结果替换。

已发布的选择规则为：将所有已审计失败按 **(固定 task_order 索引, seed 升序)** 作一次整体排序，取前三个不同 case，**不是逐任务轮询**。其固定结果为 BiPeg4、Peg1、Peg12；plan SHA256 `c869ab903e5537c85b6a300e23a174599e118fd2b08b56f773cdb0daf4be6539`。每个 case 仅做 1 次新 B0 replay，现已完成 3/3 有效失败确认，初态和 normalized ledger 一致，总额外 142 步，模型/API 调用均为 0，详见上述报告。原规则是任一个不一致/未知/转成功就不启动优化、不换 case 补足；本次均满足。该检查只确认这 3 个 case，不宣称全部 120 个环境确定无噪声；最终程序方差仍需后续独立 replicate 研究。**本门槛已完成，不再列为未决项或另跑确认。**

不得改成功阈值、削弱原语或专挑失效环境制造提升。如果 headroom 或重复性门槛未达，暂停本修复主张，任何新扰动 benchmark 另立协议，不能悄悄把原 benchmark 改难。

第一轮只作可行性决定，以下门槛不是统计检验：

1. **技术停止：** 任何 source/evaluator/观测漂移、隐藏新增模型请求、实际模型/usage 不可核对、case 泄漏或不明进程，立即停止该 campaign 后续启动并保留证据。
2. **无可行修复：** 五条件均没有任何被接纳修改，停止扩大 optimizer 规模，先报告失败结构；不得追加未登记的“再试一次”。
3. **选择/验收流程不获支持：** A1 的最终 **120 个开发 case** 成功数未超过 C1/B4，或相对 B0 出现任何新增成功→失败，先不扩大 A1 的优势主张。可报告摘要/trace等基线收益，但不能事后换指标宣布 A1 胜出。
4. **可扩展信号：** A1 比 C1、B4 各至少多 2 个净开发成功，并在完整 120-case 审计相对 B0 无新增成功→失败；所有相关分支预算/证据合格。只建议扩大开发复核，不宣称显著；这不是 120 个未见场景，许多场景已用于 bootstrap 或选测试。
5. **后续扩展提案：** 全 10 任务、dev bank 0–39、至少 3 个独立搜索 replicate、每分支 4 轮，仍报告天花板任务且不挑换源。该阶段不属于本轮执行计划，需先另行冻结预算和运行顺序，再看方法稳定性/消融；如要归因 regression gate，加入同预算 A1-no-regression。不得直接从首轮跳到最终 1000–1099。

开发阶段之后，只能在另行冻结的 validation 区间上评价预先限定的 finalist/配置并选择一次；原 40–79 提案已因历史暴露撤回，当前没有替代区间。不能基于逐局 validation 失败继续无限编辑。最终 1000–1099 仍仅为待冻结提案；完成历史核查并冻结后，才用于最终方法的统一一次性评测，覆盖全部 10 任务，逐任务分母固定。被多次访问的 split 必须重新标注角色，不“恢复”为 test。

## 9. 指标、产物与论文措辞

除最终成功率，最少报告：

- 每任务/场景分子分母与宏平均；已知源 seed 0 单列；ActiveTrack 另报完整存活、丢失及可核验跟踪误差，不把没有采样的误差当零。
- 每修复一个失败场景的累计模型 token、HTTP/有效回复、候选数、rollout、动作步与墙钟；完整 source/bootstrap/search/selection/evaluation 成本分开。
- 修复候选接纳率、被拒原因、R 内回归率、R 外同任务开发回归率、validation/test 泛化落差；所有 rejected candidates 计费。
- 不同搜索 replicate 的分布和配对差异；任务只有 10 个，场景不是互相独立的新任务。统计分析需按任务和搜索 replicate 分组，预声明方法，避免挑一个优化 seed 的最好结果。

必存产物：不可变 manifest、source和parent hash、原始优化请求/回复及usage、反馈包hash、候选完整代码与diff、测试选择前的bank/PRNG/ranking快照、全部 rollout结果/原生ledger/初态hash、接纳理由、预算账本、最终未被反馈的审计报告。报告可区分失败原因“模型假设/公开trace证据/经对照验证的结论”，不能把一个语言解释当成物理因果证据。

如果证据只支持“更多尝试有效”“同任务脚本更成熟”或“现有原语执行很强”，应据实写成移植基线或负结果。只有在与等预算 B2/B3/B4/C1 和必要消融比较后，反例选择/验收规则仍显示可重复的测试效率或泛化收益，才值得进一步论证 A+B 的研究贡献；普通反思和 skill memory 不足以保证新颖性，更不构成 A 会发表保证。

## 10. 实现、冻结与执行状态

实现入口如下，所有运行证据仍须由独立审计器验证，不能只相信序列化的 `valid=true`：

| 模块 | 职责 |
|---|---|
| [candidate.py](../repro/repair/candidate.py) / [episode.py](../repro/repair/episode.py) | 完整候选与祖先链校验；原生 runtime 离线执行；不改 P0 |
| [feedback.py](../repro/repair/feedback.py) / [selection.py](../repro/repair/selection.py) | 已审计公开文件抽取、缺失值、窗口、七场景选择和冻结排列；无模型/环境执行 |
| [prompts.py](../repro/repair/prompts.py) / [generation.py](../repro/repair/generation.py) | 相同信息边界、精确 request bytes、一次 submit_candidate、实际 model/usage 审计 |
| [audit.py](../repro/repair/audit.py) | 从原始 artifact 复核源、响应、原生结果、初态与成本 |
| [suite.py](../repro/repair/suite.py) / [production.py](../repro/repair/production.py) | 原始 120 refs 重审、单进程串行调度、缓存与逻辑 slot、gate、终局固定开发审计 |

反馈/选择器的 35 项纯合成测试已在 Windows 与 WSL 通过，连同提示词测试共 44 项通过；不运行模拟器或真实模型。覆盖 anchor∈R 时 b=3、缺失不补值、跨 policy hash 不借失败、周期角环绕、同距 tie-break、选择快照、方法输入同字节、场景顺序置换和整事件裁剪。调度与最终审计还有独立测试，完整验收以冻结版本的测试记录为准。

启动 manifest 绑定本协议文本、全部实现/prompt/工具 schema、source/evaluator/environment identity、120 个原始 refs 与主机 opaque ID 映射、P0/祖先链、每分支两个名额、30 次完整顺序、F/C1 排列、HTTP 截止/零重试、1260+3 slot 预算、缓存、停止门槛和统计口径。30 次顺序为 round 外层、固定 task order 内层，每 task/round 将 `(B2,B3,B4,C1,A1)` 左移 `(task_index+round_index) mod 5` 后顺序执行。复用时重审原 bytes；resume 选择快照只含 `origin_slot_index < 当前 slot` 的同 policy 结果，不能提前读后续候选的反馈。

凭证只进入生成子进程的传输 headers，不进入评估子进程、模型 payload 或结果文件。秘密回显检测覆盖原字节和 JSON 解码字符串，包含嵌套工具参数；命中则只保存 hash/长度与拒存标识。未支持 Content-Encoding 同样拒绝存储不透明 raw body；超响应 byte 上限只记已收长度与前缀 hash，不截断后解析。占位记录不等于已保存完整原响应。

本文件发布时，114/120 基线与 3/3 额外确认已完成，**v3 repair 搜索仍未执行，也未报告候选收益**；v2 的已消耗请求及技术停机见第 0 节。在 v3 首候选前完成代码和协议冻结；之后改变任何方法/预算/模板/停止规则均须建立新协议版本，保留旧结果。validation 替代区间和最终 test 均未冻结；当前计划只支持已知开发场景的可行性结论。
