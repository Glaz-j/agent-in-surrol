# PyRUA-SurRoL

**A controlled evaluation of Astra-powered robot agents across ten SurRoL tasks.**

在相同 Astra 路由、结构化状态与机器人原语下，比较直接工具调用、ReAct、Code as Policies、CodeAct 和原生在线 PyRUA-Lean，覆盖单臂、双臂、相机运动和目标跟踪。

## Current study: online-agent evaluation

**当前目标是完成评测论文，比较成功率、请求推理强度、资源用量、耗时与稳定性。** 正式协议包含五方法 × low/medium/high，以及等义指令、执行扰动、重复生成三个独立面板，共 2,700 次正式运行。基础数据是十任务各十个初始场景；跨方法、推理配置和面板的运行次数不等于独立场景数量。

| 入口 | 内容 |
|---|---|
| [已审计进度](results/agent-evaluation-formal-v1-20261117/progress.md) | 已发布批次、完整覆盖分母、成功/失败与请求用量；这是当前进度的唯一维护入口 |
| [正常与改写面板完整分析](results/agent-evaluation-analysis-2000-v1-20261118/README.md) | 绑定前 2,000 次运行的描述性结果、生成图表与逐例审阅索引；完整矩阵的统计比较仍待剩余面板完成 |
| [冻结协议与原始证据](results/agent-evaluation-formal-v1-20261117/README.md) | 不可变场景、方法、预算、运行顺序与逐批证据 |
| [正式工作清单](docs/surrol-agent-evaluation-workplan-v1-20261117.md) | 论文逻辑、必做面板与可选扩展边界 |
| [方法来源与适配卡](docs/surrol-agent-evaluation-method-cards-v1-20261117.md) | 保留机制、接口差异、原生在线与固定程序回放的区分 |
| [预登记分析方案](docs/surrol-agent-evaluation-analysis-plan-v1-20261117.md) | 配对比较、用量、时间、鲁棒性与生成稳定性分析 |
| [评测论文工作稿与构建说明](paper/evaluation/README.md) | ICLR 版式 LaTeX、PDF、图表与绑定的数据快照；目前不是完整评测终稿 |

评测论文题目为 **Evaluating Astra-Powered Robot Agents in SurRoL: Success, Reasoning Effort, and Execution Cost**。作者为 **Zhaoye Wu（吴昭烨），School of Informatics, Xiamen University（厦门大学信息学院）**。

正式实验仍在进行。工作稿只使用其说明中明确绑定的已审计快照；新发布批次不会自动改变旧 PDF。全部正式矩阵完成后再给出最终方法排名、统计比较与配置建议。所有组使用包含派生几何信息的共同接口，因此结果解释限定在该信息条件下。

当前核心评测仅使用 SurRoL；ASPIRE、GEPA 和新的恢复算法不是完成论文的前置条件。下方保留此前研究及其原始结果，供追溯；历史固定程序回放成绩不填入当前在线评测表。

## Historical research: online efficiency and program reuse

**2026-11-16 阶段记录：以完整原生在线 PyRUA 为主基线，研究保持完成能力的成本与延迟优化。**
固定程序回放只作辅助消融；下文历史 215/220、35/48、38/48 等恢复结果不证明优于原生在线 PyRUA。
新方法必须保留在线生成、执行反馈与修订能力，并与同预算的原生流程及朴素在线优化比较。
该阶段按[研究目标 v4](docs/online-pyrua-research-goal-v4-20261116.md)推进：保留 GEPA 强对照，先核验逐轮推理预算的可控性和净收益，静态提示精简为低成本备选；后续已转入上方受控评测路线。
GEPA 的[首段因策略长度校验中断](results/online-gepa-development-v1-20261116/report.md)后，[契约修复搜索已完成并审计](results/online-gepa-development-v2-20261116/report.md)，累计39次评分、2次反思。验证两组均10/10，调用37→35，但输出tokens增加27.6%、未缓存输入增加169.2%；通过原开发门槛，暂因整体效率证据不足而不追加筛选或融合。
[AgentPRO 可行性检查](results/agentpro-feasibility-v1-20261116/report.md)已完成，暂缓完整框架，等待是否存在超出提示优化的独立收益。前提验证仅在原生在线失败证据支持时进入。
原生在线轨迹的[零新增调用分析](results/native-online-profile-v1-20261116/report.md)与[测量约束](docs/online-pyrua-efficiency-route-20261116.md)作为实验基础。
新增[代理能力核查与8次探测结果](results/reasoning-capability-probe-v1-20261116/report.md)：中途固定输入的 low/high 报告推理用量出现差异；该探测本身不检验在线质量或可靠提速。当前转换路径不转发客户端输出上限，且代理内部重试不在原客户端账本中。
[20局原生在线 high/low 质量小试已完成并审计](results/native-budget-pilot-v1-20261116/report.md)：两组均10/10，low调用37→34、输出tokens减少24.7%，但未缓存输入增加12.7%。随后[60局新场景筛选已全部完成并审计](results/native-budget-screen-v1-20261116/findings.md)：原生high与固定low各10任务×3场景，均环境30/30、协议30/30；调用114→109，输出减少24.4%、未缓存输入减少10.3%，三个计费桶均下降。协议时间合计减少8.3%，中位数略增；固定low通过筛选，尚不宣称成功率非劣或通用算法贡献。
[100场景配对确认已全部完成并审计](results/native-budget-confirmation-v1-20261116/report.md)：10任务×10全新场景，原生high为99/100，固定low为100/100，协议均100/100。low调用397→361（−9.1%）、输出tokens减少26.2%、未缓存输入减少3.5%、缓存输入减少15.0%；协议时间合计减少15.9%，中位数与P90也下降。固定low通过预登记采用标准，保留为当前环境的效率配置和后续强对照；这不等于已证明可靠性更高或形成通用新算法。见[完整表格与配对不确定性](results/native-budget-confirmation-v1-20261116/findings.md)及[唯一失败的公开轨迹](results/native-budget-confirmation-v1-20261116/discordances.json)。
[136局原生在线失败复查](results/native-online-failure-review-v1-20261116/report.md)已完成，零新增模型调用：正常组一次BiPegTransfer真实失败与一次物理完成后的服务故障分开记录；“未到位仍闭爪”见于3个失败局，也见于14个成功局，不能直接当作可靠升级条件。前提验证保留为条件研究线索。

## Historical paper: recovery and reuse

**[Beyond Success Rates: Efficient and Reusable Robot Programs in SurRoL](paper/main.pdf)**

**Zhaoye Wu（吴昭烨） · School of Informatics, Xiamen University（厦门大学信息学院）**

[PDF](paper/main.pdf) · [LaTeX / build instructions](paper/README.md) · [Evidence map](paper/research-evidence.json) · [Citation](CITATION.cff)

2026-11-12 第五版预印本，共 26 页，已整合统一 100 场正常评测。采用 ICLR 2027 官方格式，署名吴昭烨、厦门大学信息学院。此前阶段保留在[阶段归档说明](docs/phase-closeout-20261110.md)。

2026-11-12 效率与恢复研究已完成十项机制的首轮筛选，以及 240 次跨任务/程序来源配对和 90 次恢复程序比较。**1,584 次独立确认已全部完成，最终审计无缺失、无新增错误。** [完整配对结果](results/efficiency-recovery-20261112/confirmation-main-report.md)已发布。 见[十项方案、开发结果与当前进展](docs/efficiency-recovery-progress-20261112.md)、[完整研究协议](docs/efficiency-recovery-protocol-v1.md)和[独立确认协议](docs/independent-confirmation-protocol-v1.md)。当前 PDF 已整合开发筛选、独立结果、完整对照、24 条引文与成本分析。

2026-11-12 统一覆盖补测已完成：每批源程序、每种离线方法均为 **10 个任务 × 10 个初始场景＝100 场**。新增 700 场全部通过最终审计，无新增模型请求。见[完整正常评测](results/normal-extension-v1-20261112/report.md)及[协议与过程](docs/normal-extension-progress-v1.md)。这是原结果发布后的覆盖扩展，原冻结结果保留。

2026-11-12 新一轮恢复研究：已完成 54 场开发试验和单列的 18 场已知失败诊断。效果检查与有界重抓在一个 GauzeRetrieve 失败场景中完成了实际修复；完整对照、额外开销和下一版算法见[恢复研究进展](docs/effect-recovery-progress-v1.md)。这些小样本不替代下方完整 benchmark，也尚未并入第五版论文。

2026-11-12 多个生成 seed 的小样本验证已完成：三个源程序组各九场，新提速恢复与旧提速恢复均为 9/9，动作步数相同，但新方法增加状态查询。新增 108 场全部审计通过；因尚未显示新增收益，按预定条件不启动完整 benchmark。见[三来源筛选结果](docs/effect-source-progress-v1.md)。

2026-11-12 随后根据用户明确要求，完成新恢复方法的 **900 场完整正常评测**，全部通过最终审计。三组源程序的效果恢复＋提速分别为 **100/100、97/100、97/100**，原融合分别为 98/100、95/100、95/100。六次重抓全部重新持物并最终成功，收益集中于两种 GauzeRetrieve 场景；相对原恢复，共同成功机械臂场景的任务平均动作步数减少 10.5%–12.6%，状态查询增加约 26%–28%。本轮零新增模型调用，复用旧基线后共比较 2,500 个不重复尝试。见[完整结果与逐次恢复](results/effect-benchmark-v1-20261112/final/report.md)、[最终审计](results/effect-benchmark-v1-20261112/final-audit.json)和[分析与采用决策](docs/effect-benchmark-progress-v1.md)。算法未重调，此前小样本筛选结论仍保留；本批使用已暴露正常场景，尚未并入第五版论文，也未新增完整扰动实验。

## Recovery research: online source-state repair

**2026-11-16: the fixed progress-control screen completes at 38/48, versus direct regrasp's 35/48.**
All 48 native attempts pass audit, with three gains and no regressions; clean
cases stay 12/12. Costs are 2,018 steps and 631 paid queries, with no model calls.
All gains are from one BiPegTransfer source program. One follows an identical
post-fault action prefix; two also change which command a fixed-time fault hits.
The [complete results and mechanism analysis](results/recovery-motion-progress-control-v1-20261116/README.md)
separate these effects and retain all ten failures. Joint-success steps fall
only 1.14% while queries rise 0.49%; this is a stronger fixed baseline, not a
learned algorithm, substantial efficiency gain or established transfer result.

The [48-case early-yield ablation](results/recovery-yield-only-v1-20261116/README.md)
has completed at **35/48**, losing all three gains of the full wrapper. All
attempts pass audit. Repeat suppression therefore matters conditional on early
yielding on this grid. The [runtime continuation interface qualification](results/recovery-runtime-suffix-preflight-v1-20261116/README.md)
now passes all **24/24 native parity checks**, including all physical actions,
costs and exact runtime metadata. It consumes 998 steps / 298 queries with no
model calls, and admits the interface to a separate generation experiment.
The [three-branch synthesis pilot](results/recovery-runtime-suffix-synthesis-v1-20261116/README.md)
now freezes matched/context, matched/context-blind and no-outcome/context
requests, with three model attempts maximum and every accepted candidate
compiled on all six source programs. No generated efficacy result is available
at this freeze.
A separate
[complete-cohort feedback projection](docs/recovery-feedback-projection-v1.md)
retains all original physical intervals and all stronger-comparator outcomes
within the existing request byte cap, with explicit precision/observation
omissions. No new generation request has been sent with this payload.

**2026-11-16: all 48 motion-segmentation transparency checks pass.**
Angle-free single-arm segmentation preserves every physical action, initial/final
state, coalesced public return, outcome and physical/query cost: 35/48 successes,
2,050 steps and 609 queries. Explicit rotations and simultaneous-arm calls stay
intact. [Complete qualification](results/recovery-interruptible-motion-preflight-v2-20261116/README.md)
includes the separately retained v1 startup failure. The subsequent
[fixed progress-control screen](results/recovery-motion-progress-control-v1-20261116/README.md)
tested paid holding probes and early yields on the same complete development grid;
this is a strong comparator, not a learned recovery result.


**2026-11-16: the 184-attempt recovery distribution is complete and audited.**
Original / endpoint / direct regrasp succeed on 16 / 26 / 35 of 48 cases.
On 40 common-support cases, direct regrasp and xy + regrasp both succeed on
33, with zero extra completions in the hindsight fixed-controller union.
Direct regrasp uses 32.7% fewer queries on their 33 joint successes, with the
same step total. Four failed regrasp episodes regain attachment but still fail
the task. All raw attempts, unsupported slots and costs are retained in the
[completed results and failure catalogue](results/recovery-failure-distribution-v1-20261116/README.md).
This is development evidence; new transferable recovery capability remains unproven.


**2026-11-16：新场景、多时机的固定恢复筛选已冻结。** 六份原生程序都交叉运行两个开发场景 seed，分别比较正常条件和第 14、22、30 步开始的三步夹爪命令故障。四组为原程序、直接终点恢复、直接固定重抓及 xy＋重抓，共 192 个计划位置、184 次原生执行、8 个明确不支持的位置，零模型调用。23/24 应用通过编译，保留旧 xy 编译器拒绝记录。见[完整计划与分母](results/recovery-failure-distribution-v1-20261116/README.md)。这一轮寻找固定强基线仍无法解决的失败，并测量控制器间是否有互补收益；冻结时尚无结果，不扩展已失败的目标更新候选。

**2026-11-16：六来源直接挂接预检全部通过。** 18/18 应用完成编译，六次关闭监控的原生重放全部成功，完整动作、公开查询轨迹、最终状态及成本与原程序一致；新增 214 步、38 次查询、零模型调用，无重试或未知成本。此前被可选变量刷新分析拒绝的 source 101 双臂程序也通过，原始数组复制和后续写入保持完整。见[完整预检结果](results/recovery-direct-coverage-v1-20261116/README.md)。该结果允许扩大开发案例，尚不证明启用恢复的收益；旧 xy＋重抓对照继续保留。

**2026-11-16：接触目标更新的 24 次四组对照全部完成并通过审计，两个新候选均未通过扩展门槛。** 正常条件四组均为 3/3；故障条件下终点恢复和当前抓取点更新均为 0/3，固定重抓及二者结合均为 2/3。两次实际目标更新都发生在双臂故障案例：一次将恢复后距当前抓取点的误差从约 6.33 毫米降至 0.99 毫米，但后续仍未重新持物或完成任务。组合方案在五个共同成功案例上的步数和查询与固定重抓完全相同。见[完整结果、物理作用与停止扩展决定](results/recovery-contact-refresh-screen-v1-20261116/README.md)。新增 929 步、432 次查询、零模型调用；保留固定重抓对照，不扩大这两个候选的 seed 或进入完整 benchmark。

**2026-11-16：双臂失败的两次观测重放完成，完整行为一致。** 正常执行成功（37 步、28 次查询），故障执行失败（50 步、30 次查询）；新增观测没有改变动作、公开轨迹、最终状态或结果。故障恢复下降阶段连续三步的 EEF 横向命令确实被工作区边界裁剪，每步削去约 4.47 毫米；最终夹爪尖端距目标约 4.26 毫米，角度也未收敛，恢复代码因未到位退出且未闭合夹爪。见[命令裁剪与完整审计](results/recovery-workspace-probe-v1-20261116/README.md)。这定位了实际执行约束，不证明目标对所有动作不可达，也不构成新算法收益。两次重放共 87 步、58 次查询、零模型调用；后续应验证具体物理恢复及原程序续行，保留固定重抓与等预算对照。

**2026-11-16：旧反馈中的平移信息核查完成。** 实际提交给模型的 30 条轨迹、257 个机械臂动作区间，以及最新 64 次执行按旧编码重建的 514 个区间，目标均保持不动；利用旧有目标／夹爪／物体相对抓取点向量即可重建平移，最大误差低于 1.4e-17 米。保留 12 条被拒绝候选记录，零新增模型／机器人调用。见[完整信息核查](results/recovery-feedback-geometry-audit-v1-20261116/README.md)。这否定了这些案例中“编码丢失平移”的解释，不代表模型实际完成了该推断。下一步仅重放已有双臂正常／故障两个案例，记录 EEF 命令裁剪并要求完整行为一致，见[观测协议](docs/recovery-workspace-probe-v1.md)；不修改控制器，也不因此启动新一轮模型合成。

**2026-11-16：程序配对上的 64 次固定控制器测试全部完成并通过审计。** 四种控制器正常均为 8/8；原程序、xy 终点恢复和完整位置更新的故障成功均为 0/8，固定 xy＋容差重抓为 6/8。每种条件的八次执行来自四组源程序／场景的两个代码版本，不能视为八个独立场景。两种写法没有出现成功或成本偏好的交叉；在本次候选库中，按代码版本分别挑选控制器也不能超过同一个最佳固定控制器。完整位置刷新让两份正常 inline 程序各多走十步，固定 xy 对两种写法均能避免这项开销。新增 2,478 步、898 次查询、零模型调用。见[完整结果、真实恢复与后续决策](results/recovery-suffix-pair-controls-v2-20261116/README.md)。暂不扩大代码条件化选择器；保留更强的固定重抓对照，继续核查双臂重抓失败和独立搜索稳定性。

**2026-11-16：四组程序配对的八次原生执行全部通过一致性审计。** 将已保存的高度表达式重新代入后续动作后，四组程序的完整动作、观测、最终状态、成功结果和成本均与原程序一致，指定边界的物理状态和实际动作参数也完全相同；但剩余代码读取的变量不同。新增 280 步、46 次查询、零模型调用。见[完整配对证据](results/recovery-suffix-pair-parity-v1-20261116/README.md)。这为代码信息的干预实验提供了可控配对，尚未证明不同恢复选择更好；六份源程序中另外两份没有符合该构造的表达式，仍保留在覆盖统计中。

**2026-11-16：剩余程序表示完成静态预检，尚未用于机器人决策。** 新原型跟踪变量复制／覆盖后的显式依赖，并保留后续动作顺序、机械臂、夹爪命令和步数上限。九项测试通过，包括五份已支持源程序全部 24 个位置的变量改名检查；10 个位置的后续代码完整支持，14 个明确保留条件分支或数组写入的未知部分。这批真实代码中没有发现旧描述遗漏的额外目标变量依赖。见[预检结果与限制](results/recovery-suffix-context-preflight-v1-20261116/README.md)和[下一步配对机制实验设计](docs/recovery-suffix-mechanism-pilot-v1.md)。该原型尚不构成恢复效果或算法贡献。

**2026-11-16：四个生成恢复候选的 48 次测试全部完成并通过最终审计，没有候选通过扩展门槛。** 两个候选均为正常 3/3、故障 1/3，另两个故障 0/3；生成／固定触发条件没有改变完成结果。最强生成候选低于单参数容差对照的故障 2/3，在共同成功案例上也没有节省步数或查询。新增 1,838 步、883 次查询、零模型调用。见[完整对照与成本](results/recovery-grasp-refinement-screen-v1-20261116/README.md)。本轮不扩到完整 benchmark；下一步验证剩余程序依赖是否提供必要的恢复决策信息。独立搜索仍在运行。

**2026-11-16：单参数重抓对照完成 12 次原生执行，全部审计通过。** 只把接触下降容差改为 0.5 毫米，就将三个故障案例的恢复从 1/3 提升至 **2/3**；正常案例保持 3/3，四个共同成功案例的步数和查询均不变。新增成功是 PegTransfer，BiPegTransfer 仍失败。这是需要超过的更强手写基线，不是新算法贡献。见[完整配对结果](results/recovery-grasp-tolerance-control-v1-20261116/README.md)。四个自动生成候选的 48 次正常／故障对照现已完成，结果见上方。

**2026-11-16：恢复代码合成进入多步物理恢复验证。** 夹爪命令故障使三个任务的固定端点恢复均失败；[手写重抓对照](results/recovery-grasp-repair-pilot-v2-20261116/README.md)修复了其中一个，正常案例保持 3/3。首轮生成候选的[12 次完整测试](results/recovery-grasp-synthesis-screen-v1-20261116/README.md)全部执行有效，但两种触发条件均为正常 3/3、故障 0/3，没有新增物理恢复动作，未通过迁移门槛。随后修订请求出现字符串 schema 共享错误；[两次失败调用及 47,478 tokens](results/recovery-grasp-refinement-v1-20261116/README.md)完整保留，[修正版](results/recovery-grasp-refinement-v2-20261116/README.md)只纠正非标识符字段约束，消息和模型设置保持相同。独立搜索仍在运行，不能将这些开发修订当作独立重复。新一轮[文献边界与判别实验](docs/recovery-continuation-novelty-update-20261116.md)进一步要求验证物理恢复与剩余程序状态之间的关系；目前尚未建立通用算法贡献。

**2026-11-16：68 次单变量对照全部完成，没有超过完整固定 xy 控制器。** 九个可配对开发案例中的 24 个变量位置全部通过执行、共同前缀和保持分支轨迹审计。单独更新高度足以造成 NeedlePick 和 BiPegTransfer 两个正常案例失败；五个位移案例中，位置向量的 xy／整体更新能够恢复成功。但全部分支均没有比完整 xy 控制器多完成任务，也没有达到预设的 10% 成本节省门槛。新增 2,794 步、1,187 次查询、零模型调用。见[完整结果与原始证据](results/recovery-binding-interventions-v1-20261116/README.md)。这一干预空间不再启动策略生成；下一步先验证独立的[夹爪执行故障接口](docs/recovery-gripper-fault-smoke-v1.md)，研究需要实际恢复动作的失败。

**2026-11-16：新程序上的 62 次固定规则对照已完成，全部通过审计。** 在十个共同支持的正常／位移场景中，原程序为 2/10、简单物理恢复为 5/10、选择性更新为 9/10、xy 更新为 **10/10**、全部更新为 8/10、张爪更新为 9/10；另外两个不支持的场景仍保留在每种方法的 12 场计划分母中。选择性更新在一个正常抓取程序中覆盖了历史高度参考，导致搬运阶段再次抬高；全部更新还造成一个正常双臂交接退化。新增消耗为 62 次执行、2,485 步、856 次查询、零模型调用。见[完整结果与机制分析](results/recovery-fresh-source-screen-v1-20261116/README.md)。目前最强的仍是固定 xy 规则；下一步用保持执行前缀一致的单变量干预区分更新收益与历史参考破坏，没有自动学习方法被放行到最终 benchmark。

**2026-11-16：六份新原生程序已完成采集和忠实回放验证。** 两个生成场景 seed × 三个任务全部保留，六份程序的初始状态、完整机器人接口调用记录、动作步数和最终结果均与生成时一致。新增回放为 6 次、214 步、38 次状态查询、零模型调用；源程序采集另外消耗 32 次 HTTP 调用、398,572 tokens。见[原始回放审计](results/recovery-fresh-source-replay-v1-20261116/README.md)。五份程序的五组固定恢复对照完成编译，另一份双臂程序的五组对照均因不支持的状态依赖表达式被拒绝，覆盖率仍按 5/6 报告。随后的[62 次开发筛选](docs/recovery-fresh-source-screen-v1.md)已完成，结果见上方；此前失败的生成候选仍未获准进入最终评测。

**2026-11-16：Astra 生成策略的 54 次筛选已完成，未超过固定规则。** 四个候选与五个固定对照在全部六个开发场景上通过执行审计；三个生成候选为 6/6、233 步、110 次查询，另一个为 3/6。轨迹核对发现，前三者分别完整复现了固定选择性更新或固定 xy 更新的行为；四个候选均未通过扩展门槛。见[结果与研究决策](results/recovery-binding-candidate-screen-v1-20261116/README.md)。两次生成请求共报告 18,834 tokens，原始接口拒绝和修订成本均保留。下一步采集新的原生开发程序，检验表示与规则的边界，不将本轮候选直接扩到最终 benchmark。

此前选择性更新已实现在线运行，48 次原生执行全部通过审计。在三个已见程序、两个场景 seed 的正常／位移条件下，共 12 个场景：不更新变量为 8/12、全部更新为 8/12、张爪时更新为 11/12、在线选择性更新为 **12/12**。选择性更新使用 469 个动作步、214 次状态查询；张爪对照为 477 步、214 次查询。全部场景均纳入统计，控制器不读取参考轨迹或故障时间。见[完整结果](results/recovery-online-binding-v1-20261116/README.md)、[最终审计](results/recovery-online-binding-v1-20261116/final-audit.json)和[冻结协议](docs/recovery-online-binding-v1.md)。

此前[84 次六组诊断](results/recovery-joint-state-diagnostic-v2-20261116/README.md)验证了选择性写入程序变量的作用；[684 次恢复策略学习实验](results/recovery-policy-learning-v1-20261116/README.md)未发现生成的新物理恢复代码带来额外行为或能力。当前在线方案仍是固定规则，下一步研究自动学习哪些绑定应更新、哪些参考值应保留，并在新生成的程序上检验迁移。[30 份现有源程序的接口检查](results/recovery-binding-source-coverage-v1-20261116/README.md)明确记录了条件分支、增量赋值和相机控制的支持范围。独立搜索稳定性研究仍在进行；本轮结果尚未并入第五版论文，不替代完整正常 benchmark。

## Program-learning research: three A+B studies

**2026-11-16：多步重抓对照完成十二次原生验证。** [V2 完整结果](results/recovery-grasp-repair-pilot-v2-20261116/README.md)同时通过动作和工具调用级审计，两种组合均为正常 3/3、故障 1/3；NeedlePick 用十步重抓恢复任务，总计 42/50 步，正常场景的配对步数与查询数均未增加。PegTransfer 和双臂下降阶段仍未到达抓取点，后续任务失败。本轮新增 484 步、222 次查询、零模型调用。[V1](results/recovery-grasp-repair-pilot-v1-20261116/README.md) 的步长越界错误与 434 步、196 次查询成本全部保留。下一轮[恢复程序与触发条件合成](docs/recovery-grasp-synthesis-v1.md)加入有反馈／无结果反馈及生成／固定触发条件对照；当前有效结果仍来自手写恢复。

**2026-11-16：夹爪命令故障暴露了固定恢复的能力边界。** [六次接口验证](results/recovery-gripper-fault-smoke-v1-20261116/README.md)全部通过：三个源程序正常时成功，故障时失败；关闭故障与原回放完整轨迹一致。随后[十二次固定恢复对照](results/recovery-gripper-fault-controls-v1-20261116/README.md)也全部通过审计：简单继续移动与固定 xy 都保持正常 3/3、故障 0/3，六组配对动作记录完全相同。两批新增共 664 步、246 次查询、零模型调用。双臂故障记录到持物约束丢失，单臂故障影响抓持建立过程。下一步用[有界多步重抓对照](docs/recovery-grasp-repair-pilot-v1.md)检验恢复动作的需求，再研究自动合成与适用条件。

三套方案均按 A 单独、B 单独、独立组合和联合方法推进，并加入各自的简单或结构对照。**11 月 15 日：三套方案的主实验、完整审计和成本核对已完成。结果没有显示联合算法超过最强简单对照。** 见[完整结果与实验范围](docs/program-learning-results-20261115.md)；完整算法、历史尝试与成本范围见[研究工作计划](docs/program-learning-workplan-v1.md)。第五版论文的主张未更新。

| 方案 | 已完成的证据 | 尚待完成 |
|---|---|---|
| 主动诊断＋可迁移修复算子 | [七组完整对照](results/diagnosis-operator-factorial-v1-20261112/final-analysis.md)，每组 160 场；[直接修复、文字与代码检索对照](results/repair-transfer-controls-v2-20261112/final-analysis.md)已完成。本批没有主动诊断或联合方法的额外收益 | 与其余方案汇总比较并明确适用范围；不将有限检索对照称为完整复现外部方法 |
| 执行／监测共同进化＋资源分配 | [完整自适应实验](results/adaptive-monitor-factorial-v1-20261112/final-analysis.md)已通过审计：原程序 160/220、联合 180/220、随机搜索 210/220；[完整原始证据](results/adaptive-monitor-factorial-v1-20261112/native-evidence-publication.md)、机制分析和成本汇总均已公开 | 与剩余技能版本一起完成研究收尾 |
| 技能结构学习＋条件化版本选择 | [V3](results/skill-group-factorial-v3-20261113/calibration-closure-analysis-001.md)、[V4](results/skill-group-factorial-v4-20261113/calibration-closure-analysis-001.md) 和 [V5 完整消融](results/skill-group-factorial-v5-20261113/calibration-closure-analysis-001.md)：联合均为 163/220，A 均为 165/220；V4/V5 的 A 在 BiPegTransfer 上各比固定初始技能少 60 次查询。[V2](results/skill-group-continual-v2-20261113/final-analysis.md) 、[V3](results/skill-group-continual-v3-20261113/calibration-closure-analysis-001.md) 和 [V4 持续学习](results/skill-group-continual-v4-20261113/calibration-closure-analysis-002.md)：各自 27 个检查点均为 140/160，未接受技能更新 | 消融 V3–V5 和持续学习 V2–V4 的完整审计及原始记录均已提交；[最终原始记录校验](results/skill-group-continual-v4-20261113/raw-publication-verification-001.json) |

方案一原程序与联合方法均为 138/160，被动算子学习与文字／代码检索均为 142/160。四个新增成功来自另一份 PegTransfer 源程序，未见任务没有成功率提升；文字经验与算子方法成功结果相同，少用 560 次查询。方案二扩展对照为直接修复 158/220、文字与代码检索各 162/220；完整分析同时保留直接在线重规划 193/220 及其运行时模型成本。

技能实验的最新修订使用[通过 90 场原生审计的可达性编译器](results/skill-reachability-preflight-v1-20261113/report.md)，修复不可达代码触发错误类型检查的问题，保留原生检查器。V5 消融和 V4 持续学习沿用各自此前的场景库，属于公开开发过程中的修订研究。旧版本、失败请求和验证成本全部保留；它们不是新的独立确认数据。

历史 [V5 执行快照](results/skill-group-factorial-v5-20261113/execution-snapshot-001.json)和 [V4 持续学习阶段审计](results/skill-group-continual-v4-20261113/learning-prefix-audit-002.json)继续保留；现在已有对应的完整最终审计。全部 9 组主实验／API 实验也已完成[审计与成本账本核对](results/program-learning-costs-v1-20261113/complete-main-cost-binding-001.md)。开发、验证、失败与历史模型成本分别记录，共享数据和实际消耗不等同于全流程等成本比较。另有已公开原始证据的 [API 文档配对小实验](results/monitor-api-contract-pilot-v1-20261113/summary.md)：完整文档恢复为 11/12，简略文档为 7/12，token 消耗接近翻倍；尚未进行完整确认实验。

## Full-task normal benchmark: 100 scenes per source and method

以下表格属于已归档的效率与恢复研究，与上方仍在推进的三套程序学习实验分开报告。

| 程序来源 | 原程序 | 提速 | 恢复 | 提速＋恢复 | 提速＋简单标志 |
|---|---:|---:|---:|---:|---:|
| 0 | 97/100 | 98/100 | 100/100 | 98/100 | 98/100 |
| 1 | 93/100 | 91/100 | 98/100 | 95/100 | 95/100 |
| 2 | 87/100 | 95/100 | 96/100 | 95/100 | 95/100 |

The native-online reference achieves **99/100** on the same 100 scenes and is counted once. Every offline arm has zero online model calls. Recovery alone has the highest observed offline completion in each source. Compared with recovery, the combined controller reduces task-macro steps by **11.88%, 11.77%, 13.83%** on **58, 55, 57** paired successful PSM scenes, while losing some full-denominator completion. The complete report retains all ten per-task rows for each source.

## Separate manipulation disturbance evaluation: 36 scenes


| Program source | Original stress | Speed + recovery | Speed + simple flags |
|---|---:|---:|---:|
| 0 | 24/36 | 36/36 | 36/36 |
| 1 | 18/36 | 29/36 | 31/36 |
| 2 | 19/36 | 35/36 | 36/36 |

All combined arms execute without online model calls. Against recovery alone, task-macro physical steps fall by **12.86%, 12.79%, 11.45%** on **34, 28, 27** paired successful disturbance scenes. The balanced 100-scene normal scores are reported above; the original 30-scene source views remain in the historical frozen report. Complex progress monitoring does not beat simple flags in paired completion. These are separate source cohorts, not a pooled success rate.

On source-zero stress, local-only, local-first, and periodic execution all achieve **36/36**, using **0, 6, 69** model calls. The full report retains all regressions, uncertainty intervals, native service faults, and construction costs. See the [final audited analysis](results/efficiency-recovery-20261112/confirmation-main-report.md).

![Independent paired success effects](paper/confirmation/paired_effects.png)

## Earlier interface and reuse results

| Experiment | Result | Report |
|---|---|---|
| Astra native integration: 10 tasks × 10 seeds | **99/100**; 89/90 goal successes + 10/10 ActiveTrack 500-step survivals | [Full baseline](results/astra-20261107/report.md) |
| Cells vs. primitive tools: 100 matched pairs | **99/100 each**, **382 vs. 708** model replies, **4,550,805 vs. 8,525,375** total tokens | [Paired comparison](results/astra-paired-200-20261107/report.md) |
| Ten frozen seed-0 programs | **10/10** source replay; **88/90** other development scenes; no online LLM calls | [Fixed-policy evaluation](results/offline-fixed-dev1-9-20261107/report.md) |
| Budgeted repair: 3 tasks × 40 development scenes | **114/120 → 119/120**, five repaired failures, zero new regressions | [Complete repair study](results/repair-development-v3-20261107/final/README.md) |

The paired comparison reduces model replies by **46.0%** and total tokens by **46.6%**, while state-changing primitive calls remain almost identical (**421 vs. 420**). The adapter supplies exact state, expert knowledge, derived targeting points, and shared control primitives. ActiveTrack survival and tracking quality are reported separately. Repair uses a known development bank with one search replicate.

![Interface efficiency across all ten tasks](paper/figures/interface.png)

![Repair outcomes and regressions](paper/figures/repair.png)

## Reproduce and inspect

The paper can be compiled from its committed tables and vector figures without model access or a simulator:

```bash
python paper/build.py
```

See [complete manuscript reconstruction commands](paper/README.md) for earlier-study, screening, independent, and case-study assets. The generators preserve source hashes and validate report totals; the release manifest binds the integrated PDF and sources.

| Resource | Entry point |
|---|---|
| Local environment and pinned dependencies | [Installation and validation](docs/local-setup-20261107.md) |
| Native execution integration | [Native audit](docs/native-reproduction-audit.md), `repro/pyrualean_plugin/` |
| Matched-interface protocol and evaluator | [Protocol](docs/paired-mechanism-protocol-20261107.md), [code](repro/paired/README.md) |
| Frozen-policy execution | [Code and commands](repro/offline/README.md) |
| Repair protocol and evaluator | [Frozen v3 protocol](docs/repair-development-protocol-v3.md), [code](repro/repair/README.md) |
| Ten-mechanism efficiency/recovery campaign | [Progress and evidence](docs/efficiency-recovery-progress-20261112.md), [development manuscript components](paper/campaign/README.md) |
| Frozen independent confirmation | [Protocol](docs/independent-confirmation-protocol-v1.md), [analysis and manuscript commands](paper/confirmation/README.md) |
| Campaign resource accounting | [Scope and current inventory](docs/campaign-cost-accounting-v1.md) |
| Remaining BiPegTransfer seed-4 failure | [Physics diagnostic](docs/bipeg-seed4-physics-diagnostic-20261107.md) |
| Complete earlier project notes and setup commands | [Historical README](HISTORY.md) |

```bash
bash scripts/setup_third_party.sh
python3.11 -m venv envs/surrol-py311
envs/surrol-py311/bin/pip install -r requirements.txt
```

For the Astra-compatible environment, follow the version pins and launcher instructions in the local setup document. Credentials remain local. All historical failures, rejected candidates, intermediate reports, and raw experiment evidence are retained; manuscript preparation launches no new experiments.

## Repository map

- `paper/`: ICLR-format manuscript, PDF, bibliography, generated figures, evidence hashes, build scripts.
- `repro/code_as_action/`, `repro/pyrualean_plugin/`: SurRoL adapters and native PyRUA integration.
- `repro/paired/`, `repro/offline/`, `repro/repair/`: experimental protocols and execution.
- `runs/`: original programs, responses, execution ledgers, and process evidence.
- `results/`: independently checked reports, provenance, and analysis figures.
- `docs/`: frozen plans, environment instructions, diagnostics, and historical analyses.

## Upstream work

Built on [SurRoL](https://github.com/med-air/SurRoL) and [PyRUA-Lean](https://github.com/DAGroup-PKU/PyRUA-Lean). Pinned revisions are `a903fa6de40b41e1cad12ddd2d4a6758ec78e817` and `20dbb21e823030077ff4ddd4463cb91e36277515`, respectively. Upstream dependencies and retained audit snapshots keep their original licenses (SurRoL: MIT; PyRUA-Lean: Apache-2.0).

Please cite the project preprint and the relevant upstream papers; bibliographic entries are in [paper/references.bib](paper/references.bib).
