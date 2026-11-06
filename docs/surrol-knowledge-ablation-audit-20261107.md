# SurRoL「仅 API / 通用知识」消融：只读准备审计

日期：2026-11-07。状态：设计建议，**没有生成候选，没有执行提示变换，没有调用模型、仿真或安装器，也没有改动任何运行源码/知识文件**。当前 repair v3 的 prompt、P0、反馈、预算与冻结身份均不变。

结论：可以先做可重建的 **knowledge recipe/history deletion**，衡量显式知识段落的增量贡献；不能把这个条件直接叫“无专家”或严格“API-only”。现有 API 文档本身混有操作配方，观察中的 `grasp_point/place_point` 和 `track()` 也已编码人工设计。严格 API-only 需要另外审查一份最小、准确的契约文本，不能靠把整个文档块删掉来实现。

## 1. 依据及真正进入模型的路径

本审计落实 `docs/native-reproduction-audit.md:77–95` 的建议，尤其 92–95 的“仅 API/通用知识”消融；99–103 已指出历史 PegTransfer seed 4 用于知识修订，不能将既有场景称为未见测试。

当前内容至少有四层，必须逐层盘点：

| 层 | 精确源位置（行号从 1 开始，含端点） | 实际作用 |
|---|---|---|
| 知识拼接 | `repro/pyrualean_plugin/install.py:42–46,84–93,121–127` | 所有 PSM 任务都会看到 `surrol.md + surrol_bimanual.md`；所有 ECM 任务都会看到 `surrol_ecm.md + surrol_track.md`。不是只送当前任务的一节。`-novla` 文本与 full 相同，不能把 `--primitives no-vla` 当知识消融。 |
| 自动 API | `resources/external/PyRUA-Lean-main/src/pyrualean/prompt.py:65–103,166–238` | 从 robot class、公共方法、property、result dataclass 的 docstring 渲染，含字段语义和示例/建议。单删 Markdown 不会删掉这里的配方。 |
| 共享提示与更正 | `repro/paired/runtime.py:73–90,126–161`; `repro/paired/corrections.py:9–43,46–79` | 同一 API、知识、task card 供两个接口。先修 BiPeg goal 描述、ActiveTrack 配对轨迹说明和 ECM 图像描述，再拼接 prompt。 |
| Task card / 任务目标 | `repro/pyrualean_plugin/hosts/surrol_native.py:82–94,240–305,309–337` | 任务语言、成功判据、动作模式、单位、初态和派生抓放点。目标不是可删掉的“答案”；去掉它会改变问题定义。 |
| 直接工具 schema | `repro/paired/primitive_tools.py:74–97` | 参数来自方法签名，description 只写“Call the documented …”。当前没有第二份长 recipe 注入；实际 recipe 来自共享 API/知识。 |
| repair 继承 | `repro/repair/prompts.py:83–119` | 从冻结源 prompt 精确抽取 API 至 Task card 之间的整个区段，另保留静态卡字段。改磁盘知识不会消除已经冻结在 P0 和 task context 中的知识。 |

已只读核对 200 局的四个实际输入，prompt SHA 与各自 `runtime/protocol.json.prompt_sha256` 相等：

| `runs/astra-paired-200-20261107/<cell>/runtime/prompt.txt` | SHA256 | 可复核范围 |
|---|---|---|
| `NeedleReach_s0_cells` | `7d08a8fa5321cb586d34a83f2037fd6dae8c77eabc298baf83b83d6245bb8f57` | API 28–343；单臂知识 344–552；双臂知识 556–711；task card 从 713。即使 NeedleReach 也看见双臂 recipe。 |
| `BiPegTransfer_s0_cells` | `c17acaae88e006ae093b23421ad6c2c132ab0311b68fb11d6e8a690bad08a949` | 同样的 API/知识边界；API 168 附近仍有“4–5 steps”，248 附近仍有高处释放。 |
| `ECMReach_s0_cells` | `ea51171f358000e0936cb1f17a8626202f5a770d4127fde3e9e919deedfd2777` | API 28–487；ECM 知识 488–602；tracking 知识 606–766；task card 从 768。 |
| `ActiveTrack_s0_cells` | `edb2fe73663849a9dbe450c46778864e13a701ca6beb30d75903c86a5659c265` | API/知识边界同 ECMReach；shared scoring 为 500 步 survival，不能让旧知识覆盖。 |

这些行号只定位上述已哈希 prompt，不应套到其他版本的提示上。本次未重放上述 episode。

## 2. 必须保留的契约与任务信息

“API-only”仍须给出足够信息让模型合法调用、知道目标和理解返回值，而不是只剩函数名。

| 必须保留 | 源位置 | 理由 |
|---|---|---|
| 方法/属性名、参数类型、required/default、取值范围、返回 dataclass 字段 | PSM `surrol_adapter.py:974–985,1000–1031,1082–1114,1157–1173`; ECM `surrol_ecm_adapter.py:1006–1041,1057–1084,1096–1118,1166–1188,1199–1244` | 不改原语、工具 schema、默认值或可调用能力；不能删掉 `gripper` 必填、`arm`、pitch/yaw 模式差异。 |
| 世界坐标、缩放、tip 与 EEF、角度单位、NDC 与像素 | PSM knowledge 13–25；PSM API 106–121,147–162,907–923；ECM knowledge 20–21；track knowledge 16–27；ECM API 93–113,221–231,938–943 | 这些是数据解释契约。删单位会制造非预期 API 难题；目标/抓放点坐标仍保持原来公开的数值和含义。 |
| 动作步成本、预算、不能 reset、结束后拒绝 motion | PSM knowledge 29–34,177–181；track knowledge 140–141,144–149；paired runtime 91–99,126–147 | 不改 50/500 horizon、reply/wall 预算及 backend latch；`finish` 自评不作评分。 |
| 返回字段的区别 | PSM API 198–219,250–276；ECM API 153–197,278–294 | `Move.reached` 是局部原语收敛，不等于任务 success；`jaws_blocked` 是提示而不是抓取证明；`holding/grasp_constraint` 的时机须说明。不能删成“关爪 false 就失败”的错误契约。 |
| 任务目标及 mode | host `TASK_SUCCESS` 82–94 + corrected BiPeg card；ECM API 117–121；paired runtime 126–147 | NeedleReach/ECMReach 要到目标；pick/retrieve 要搬对象；peg 要达到目标 peg；handoff 要完成针交接；MisOrient 为视野方向；StaticTrack 为中心误差；ActiveTrack 为完整 500 步存活。保留目标不是附送动作序列。 |
| 摄像头可用性、图像 transport、反馈形态、Python sandbox | `_surrol_prompt.py:20–35`; paired runtime 101–124,148–157 | 两接口共用可用信息；不把图像/反馈消融混进知识消融。PSM 无图像、ECM tracking 可请求图像；纠正后的说明不能被删回错误版本。 |

只读观察、`grasp_point`、`place_point`、object pose、`holding`、segmentation centroid 均维持现有公开通道，不新增 host diagnostics，也不因为删文字而隐藏数值。观察/原语的专家设计仍在，研究问题只能是 **在这些能力固定时，显式配方文字贡献多少**。

## 3. 知识文件盘点：契约与专家配方分开

下面的成功率、步数、seed 数字均是**既有文本的声明**，本次未重新验证专家实验。

| 文件（下表简写） | 通用/API 相关范围 | 明确配方、测量经验或历史结果 |
|---|---|---|
| `K_psm = repro/code_as_action/knowledge/surrol.md` | 13–25 坐标和派生字段；29–34 步成本；63–84 grasp/holding 语义；158–181 move 返回/结束；185–193 state | 36–59 分阶段速度、四任务专家与 oracle 步数/重试余量；86–112 hover/turn/slow descent/close/lift 及 yaw 的 4/10 效果；113–118 明确 PegTransfer seed 4 修复；120–154 三段运输、peg 高处释放、0/10→10/10 和 settle 步数；195–209 完整程序/重试预算。 |
| `K_bi = repro/code_as_action/knowledge/surrol_bimanual.md` | 11–21 双臂共同动作与 gripper 命令；25–33 单 attachment 的机制；65–75 reachability 数字与失败行为（含实测先验，不能称纯 API） | 35–61 新旧爪关闭顺序、yaw 对齐代码、0/10→7/10；77–79 midline handoff；81–91 逐阶段速度；93–108 NeedleRegrasp 59/60、pitch −30°、+0.16 unit、+0.0008 scale、−x 撤退；110–140 BiPegTransfer 39/40、六阶段、3 步关闭/3 unit lift/0.7 unit carry/上撤；142–156 总流程和专家步数。 |
| `K_ecm = repro/code_as_action/knowledge/surrol_ecm.md` | 3–14 mode/API；20–21 scale；42–55 goal、servo/边界语义；59–63 roll 与 misorientation 不是同一个量 | 23–30 实测速度与 oracle 比较；32–40 ECMReach 一次调用的完整解和 40/40；65–88 seed→角度表、6° calibration、斜率求解、40/40 vs16/20；95–98 固定 −1 与“一次 +6° 足够”；105–115 完整程序和预算建议。 |
| `K_track = repro/code_as_action/knowledge/surrol_track.md` | 8–36 segmentation/NDC/px/goal/免费读取；63–64 StaticTrack 目标；84–87 ActiveTrack 无即时 success；140–149 成本和终止（其中142–143是使用建议） | 40–59 seed0 gain 表、公式/步速/增益漂移；66–80 tol=.6 的一次调用、40/40 与 seed4 描述；89–91 target/camera 速度；101–111 full-budget 一次调用和专家/oracle均值；113–136 内部控制律、ff 参数实验与“不要自己写”；151–162 完整推荐程序。 |

K_track 93–99 是旧 entropy 描述，**不是应盲删的专家解法**：paired 更正将其替为 host-pinned trajectory 协议。未来配对消融仍应保留这个更正和 shared scoring，不恢复旧“nominal seed”的条件。

## 4. API docstring 中仍会泄漏的配方

| 源及行范围 | 内容 | 纯整行删除是否安全 |
|---|---|---|
| PSM `State` 122–126 | 物体 yaw 对齐、细长物体抓取、gauze 无需对齐 | 可删该完整追加段，121 的字段/坐标定义保留。 |
| PSM `State` 129–132 | 只下探到此点、关爪后竖直提起 | 可删追加段，127–128 的派生 grasp_point 契约仍在。 |
| PSM `State` 138–146 | place_point 定义与“在运输高度释放”混在一个长段 | **不能整段删**：会丢掉字段意义/arm 对应关系。按行删140–145会让139的句子悬空；需要单独审查的最小契约文字。 |
| PSM `State` 155–158 与 `Gripper` 272–275 | attachment 的含义/建立时机与“close→lift→check”相混 | 必须保留 `False` 不足以判 grasp 失败的语义；不宜把整段当 recipe 删除。 |
| PSM `move_to` 1004–1027 | gripper 语义、默认 tol/speed 与 oracle速度/空载快移/先转后抓相混 | 默认值、正负号、角度单位、失败返回不可丢。不能因出现“expert”而删整个 Args block。 |
| PSM `move_to_both` 1097–1102 | shared-step/独立停止语义与“不够预算串行”的策略劝告 | 保留并承认残余经验；不能删掉执行/停止定义。 |
| PSM `set_gripper` 1162–1166 | 4–5 steps + 完整抓取步骤 | 可删除整个追加段；同一 `State/Gripper` 文档仍定义 delayed constraint，方法首句和 Args/Returns 保留。这仍不是清除了所有抓取配方。 |
| ECM class 925–928；`EcmState` 96–113；`Roll` 193–195 | misorientation 单位/符号与 −1 斜率和一次 probe 解法混写 | 单行边界不是语义边界，不能删除单位/判据来追求“无 recipe”。 |
| ECM `move_to` 1028–1038 | xyz/默认步长与“答案就是 desired_goal”“调满更快”混写 | default/frame 必须保留。保持原语能力时，简单 reach 本来可能由一次 `move_to` 完成，不能故意藏 goal。 |
| ECM `roll_to` 1068–1073；`roll_by` 1107–1111 | 完整 probe→线性外推解法 | 两段可独立删除；两方法绝对/相对角度、mode/Args/Returns 不变。其他 State/class 中仍有斜率先验。 |
| ECM `cvc` 1173–1178,1180–1182；`Cvc` 258–260 | 通道方向/范围与实测 0.045 gain、推荐 track | 1180–1182 和258–260可删；1173–1178包含通道语义，不能全删。 |
| ECM `track` 1210–1233 | 强控制器的实现说明、两个任务一次跑满、15–25步、不要自己写 | 1220–1233 可删 task recipe；1210–1218仍描述现有原语能力，不能假称删掉实现文字就移除了控制器。 |
| ECM `Track` 290–292 | mean/worst 单位/范围与“oracle约11px”历史比较连句 | 290包含字段定义，291–292又与其跨行连接；精确最小契约需独立编辑审查，不能把统计字段语义删掉。 |

实际 200 局提示中的对应例子：PSM prompt 168–171 的抓取 recipe、244–250 的 peg 放置建议；ECM prompt 42–44 的一次 probe 解、243 起的固定 gain 控制律。这不是只存在于未调用 Python 注释里的内容。

## 5. 可重建的保守 deletion-only 变体（提案，不执行）

### D1：knowledge-recipe/history-deletion-v1

定义：**只删除下面知识文件的完整行，API 引用、schema、task card、shared scoring/camera/budget 及 primitives 全部原样保留**。其准确名称是“知识段落配方/历史删除”；不是严格 API-only。它保留混合段里的通用操作/物理先验，避免在这一步破坏契约。

原始源文件 SHA 必须等于第 8 节；范围 inclusive，禁止模糊关键词删句：

```json
{
  "surrol.md": [[8,9],[36,59],[86,154],[164,165],[195,209]],
  "surrol_bimanual.md": [[7,7],[35,61],[77,156]],
  "surrol_ecm.md": [[16,17],[23,41],[57,58],[65,115]],
  "surrol_track.md": [[40,47],[53,59],[66,80],[89,91],[101,136],[142,143],[151,162]]
}
```

保留项不能隐瞒：K_psm 63–84 的两阶段 grasp 机制/数值、K_bi 65–75 的实测 workspace、K_track 49–52 的方向说明与混合的 `-0.6/0.045` 例子仍在，API 配方也仍在。保留该混合句是保守选择，不把它认证为“无专家”。删除了 PSM/ECM 文件里的重复字段说明，并不删除同一 prompt 中保留的完整 API 契约；后续契约核对必须证明这种覆盖。

重建次序必须明确：

1. 验证所有 source bytes SHA；按现有读法 UTF-8 + universal newline，再按 `install.py:84–93` 的顺序拼接，保留来源行映射。
2. **先在完整文本上做当前已版本化的 prompt 更正**，再删除。不能先删 BiPeg recipe 再调用现有 `correct_prompt_sources`，因为它要求旧定位段恰好出现一次（corrections.py:62–65）；那样会直接报错。ActiveTrack 也有同类 occurrence gate（67–70）。
3. 对更正片段保留来源 span：BiPeg 的 corrected paragraph 对应 K_bi138–139；pinned-trajectory paragraph 对应 K_track93–99。D1 删除前者、保留后者。按这个来源映射删行，而非在已缩短的文本上重用旧行号。
4. 剩余行顺序不变，不自动补新解法/阈值、不重编号、不做同义改写；按既有 join/strip 规则序列化。未来生成的文本、删除清单、映射、更正版本及最终 prompt 字节都必须另存 SHA；本次没有产出或声称这些未来 hash。
5. 保留当前 API/schema 原字节及 corrected task card。共有内容的两个接口 hash 应相同；不要把两接口各自独立删到不同文本。

### D2：D1 + 明确可分离的 API recipe 段删除（仍有残余）

若需要更强的文字消融，可以在**渲染后的文档副本**继续删除下列完整 docstring 段，绝不编辑 Python 类、方法或数据结构：

```json
{
  "repro/code_as_action/surrol_adapter.py": [[122,126],[129,132],[1162,1166]],
  "repro/code_as_action/surrol_ecm_adapter.py": [[258,260],[1068,1073],[1107,1111],[1180,1182],[1220,1233]]
}
```

上面是**文档来源行**，不是让人对可执行 `.py` 删除这些行；future renderer 应将已审 docstring span 映射到自动 API 字符串，核唯一匹配/源 SHA，删除该文档块，然后检查 schema/签名/字段列表完全不变。没有映射或文本漂移时应拒绝生成实验计划。当前未实现该 renderer。

D2 仍留下第4节的混合段、默认专家参数与派生 state，**不能命名为严格 API-only / no-expert**。若论文确需真正“API + 通用操作知识”，需要一次独立、共同版本化的最小契约审查：保留名称/签名/单位/合法范围/实际默认值/返回值/终止/目标，剔除 task-specific action ordering、经验对比、seed例子和调参建议。混合句必须重写为准确契约，不再是纯 line-deletion 实验；应作为另一个明确条件，同时用于 full-knowledge 对照和所有优化 methods，不能悄悄只修删知识一侧。

## 6. 纯删除的失真与既有矛盾

1. **目标不能删。** 保留任务语言、`desired_goal`、success predicate 和 ActiveTrack 完整500步生存。只删 `track(steps=...)` 示例不会让强原语不再能解任务；反之删掉目标就不再是在测专家知识贡献。
2. **派生观察本身含专家设计。** PSM `_grasp_point` 475–520 含 NeedleRegrasp arm-specific offset/midline、BiPeg offset；`_place_point` 522–545 含目标补偿。task card 272–275 明确给出可瞄准抓放点。本轮不改这些，所以不能从 D1/D2 推断“模型只靠原生 proprioception”或“无人工抓取先验”。
3. **`track` 本体未消融。** ECM 64–72 固定 gain/ff/damp，695–759 的原语逐步控制和误差采样保留。删 recipe 只改变说明文字；不能算新控制算法、VLA 替代或视觉感知改进。
4. **旧文字有事实冲突，删知识可能同时删掉误导。** K_psm75–80 说 `move_to` 的 gripper 有默认值；当前公开 signature 974–985 要求必填。PSM State133–145 的普遍 link1/peg解释也不是 corrected BiPeg base判据；corrections.py15–17只更正知识段，未重写该完整 API 字段段落。不能把消除矛盾带来的变化都当“去专家的效应”。需要未来共同契约审查，或明确残余矛盾；不回改当前冻结实验。
5. **ActiveTrack 的旧 entropy/`success` 描述不能作为新协议。** 以 paired runtime126–147 为权威，保留轨迹 pin/配对和 survival；质量由实际覆盖的 error trace另报，不能把存活当目标误差。删除 `mean_px` 的历史 oracle 比较不应删除该字段定义或覆盖要求。
6. **局部 primitive false 不是任务失败。** 保留 PSM Move 的语义与 backend scoring；消融不能额外加“任何 reached=False 硬拒”的策略规则。API return、任务 verdict 和 model finish 必须分开。
7. **暴露范围超过 seeds0–9。** 知识明确出现0–39 sweep（K_track75–77）、39/40和59/60（K_bi93/110），没有完整名单就不能推定 seed40或60以后天然未见。先登记全部既有专家、pilot、repair及人为诊断的开发暴露，再定义验证/测试；不凭数字大小给 held-out 标签。

## 7. 后续实验应如何保持可解释

- 测量对象是显式 expert-knowledge 的贡献及其与方法的交互；它是消融控制，不是新的 agent 算法。D1若没有变化，也不能证明专家知识无用，因为 API/state/primitives 仍携带先验。
- 固定模型/真实请求参数、原语、观察、预算、终止/评分和工具协议。先给所有条件做同样的正确性更正，再冻结 full-knowledge / deletion 条件的确切字节；不能一侧含旧错误、一侧恰好删除错误而不披露。
- 所有 methods 在同一知识条件下比较，包括其 P0、generation、执行与可见反馈；不能仅删优化器 prompt，却继承现有 P0 里的专家方案。每个新条件重新生成并冻结 P0，保留失败和成本；也不能把当前v3修好的策略迁入后再称 API-only。
- 明确区分“在线初始生成的提示消融”与“离线修复消融”。后者的策略、lineage、development cache和反馈都来自该条件自己的冻结源；同场景可配对，但不能复用另一知识条件的成功样例来隐式输送 recipe。
- 新的 development / validation / test 在实验前固定：开发可生成/选择策略；验证用于事先声明的停止/选择规则；最终测试不回流任何候选生成、选择器、知识修订或 P0选择。现有200和v3是开发暴露证据，不能转名为测试集。验证也不能被反复查看后称未见测试。
- 各条件使用相同 task/seed banks、初态/trajectory/image hash 和失败分母；所有方法同条件、同预算。若控制执行顺序，预先平衡/随机化以减少缓存时序混杂，不把旧固定 cells-first 的 token账单变化直接等同算法效果。
- 每任务成功分子/分母与 paired 分歧、完整生成/执行 token费用、policy/infra/unknown 分开；ActiveTrack单列 survival与有覆盖证据的跟踪误差。文本变短本身减少输入 tokens，须另报 prompt字节/输入/缓存/输出/回复数，不能把这部分全说成决策效率提升。

## 8. 本次只读源文件指纹

以下 SHA256 对完整原始 bytes 计算；行号按 UTF-8 解码后的逻辑行，不依赖 Windows显示编码。本表绑定审计内容，尚未冻结任何消融运行。

| 源路径 | SHA256 |
|---|---|
| `docs/native-reproduction-audit.md` | `bc09151c69a20fe4c5b7bea484d7d13388e221318e3a4a1c451122432f70e002` |
| `repro/code_as_action/knowledge/surrol.md` | `af4c8223454401edf9ef529f63e4d455b93b957c6e83ebda4723c1debcecda93` |
| `repro/code_as_action/knowledge/surrol_bimanual.md` | `bb6abef84569907a0b7a39459cbeb8662cb3a670fb6e496f15296b97b2f4cc82` |
| `repro/code_as_action/knowledge/surrol_ecm.md` | `187d53fa7d6445620fd2da2a4b597983ee33f4b2a12b72e72a65baf70b006ebf` |
| `repro/code_as_action/knowledge/surrol_track.md` | `9824321d15a68c9593d5d663bc6d16868960fc85463b5354e2f5cc32c083cedc` |
| `repro/code_as_action/surrol_adapter.py` | `61514ae567a7385020d13404955d3e3ee0c3ea90aab5ecad24c6830c9c67dde4` |
| `repro/code_as_action/surrol_ecm_adapter.py` | `0df5baf659996eff9a8f511c175b94a03ced2e22cda48e79bd1f12da18a3db37` |
| `repro/pyrualean_plugin/install.py` | `461f6dd9e67e2f390813fd42e3507fa581949de9192acc5cb952dd62cc63b34a` |
| `repro/pyrualean_plugin/hosts/surrol_native.py` | `b0388881c40f357c9ae28564ef241cb740ff68d075a97df147258cd8fe0f7ece` |
| `repro/pyrualean_plugin/_surrol_prompt.py` | `7635e2c97c3fdc33e70432c2dd9feddd6d08d5bc3f7a0cf1e7ae459b57963948` |
| `repro/paired/runtime.py` | `0d5e2473fbbf7bf494ca11ee623525e7ca3ced46f31928c16bfbf94a635ac101` |
| `repro/paired/corrections.py` | `a184772d8460880635df7531d637111c9adb81319f84e46d2d09556c3c641820` |
| `repro/paired/primitive_tools.py` | `aabd0ff578f55d21a1069805ee73898f1dbb31be33aff9b23e2d09214f528372` |
| `repro/repair/prompts.py` | `96cfc14ed3e37fc1d862d7b49dd5eca9d366fb035a4dade3ec2420857fef7cc3` |
| `resources/external/PyRUA-Lean-main/src/pyrualean/prompt.py` | `1655df86610ae0f68a41adfa47c27c8f8fd9ed55d25b4f645bd11b49c7f46049` |
| `resources/external/PyRUA-Lean-main/src/pyrualean/knowledge/surrol.md` | `35cbb599f707f5ce4468f0b86ffcca6561de21594cd0ae0f8bf57f2dcc748e7c` |
| `resources/external/PyRUA-Lean-main/src/pyrualean/knowledge/surrol_ecm.md` | `b28fe23c87216b74f9da668681b20e10957f5b63fc5cfba136e4b0f437f5cc61` |

本审计仅新增独立文档；没有编辑上述任何源文件、既有 raw/报告、冻结 manifest 或运行目录。文中的删除清单仍是待审提案，未应用到当前实验。
