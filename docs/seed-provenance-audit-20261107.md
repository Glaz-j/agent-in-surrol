# SurRoL 场景 seed 历史使用审计

审查日期：2026-11-07（北京时间约 02:53）。仅访问既有文件和 Git 对象；没有启动 SurRoL、reset/render 新 case、调用模型、取回远端历史或修改实验源码。审查期间 root 仍在运行既定 campaign，本文不是该 campaign 的状态报告。

## 结论与立即适用的边界

**撤回 repair 草案的 validation 40–79 提案。** 明确的旧专家开发记录已覆盖 NeedleRegrasp 40–59；另有五任务各 100 条 BC 示范的产物、采集代码和文档命令，强烈支持 0–99 已用于示范采集。后者缺逐局 seed ledger/原始启动 argv，不能提升为逐 case 独立验证，但足以使 40–79 不适合作为“从未使用”的验证区间。旧训练没有直接向当前 Astra 候选提供那些 BC 权重，不等于场景在整个项目开发史上未被使用。

**没有找到 SurRoL 1000–1099 的真实 case 运行证据；这不是未使用保证。** 当前 SAC evaluator 的默认起点是 **10000**，实际已检查调用显式用 20000 或 30000。不能把 `learning_starts=1000`、1024 的 batch size、物理步 1060、或 JSON 哈希中的数字解释为 seed 1000。最终区间仍只是一项待 root 冻结的提案，不能据本文自动启动。

root 已决定保留现有 **0–39 已知 development** 的执行范围；40–79 废弃为候选 validation，暂不另指定替代区间。0–99 的历史开发/示范暴露应在项目 provenance 台账中保守标注，并按任务保留证据级别；这不自动授权把当前 evaluator 的开发范围扩大到 99。

## 证据级别

- **A：明确历史区间记录。** 当时的 tracked 文档/提交明确说明已跑任务与 seed 范围。是项目历史运行声明，不等同于保留了逐局原始证据。
- **B：实现 + 已完成产物 + 对应命令推断。** 能证明示范确实被采集及算法如何枚举 seeds，但产物未保存起点/argv，不能排除当时未记录的覆盖参数。
- **C：仅默认值/示例/静态能力。** 不当作实际运行证据。
- **N：在指定范围内未找到。** 不推断所有其它机器、删除文件、未保留的 shell 历史、云端或未取回提交也不存在记录。

## 根仓库的发现

审查对象为 `E:/so101/project_trials/pyrua-surrol`。审查末 HEAD 为 `0eac5476a62e44c2741acae275c71ad666702f34`，本地 `git rev-list --all --count` 为 25，非 shallow；审查开始时为前一提交、24 个提交。读取所有本地可达提交的相关代码/文档/结果文本及历史 case 路径，没有 fetch。这里的“全部历史”仅指这个克隆当前可达的 Git 对象，不含丢失分支或 reflog 外对象。

| 任务/来源 | 既有证据 | 对 40–79 的判断 | 强度 |
|---|---|---|---|
| NeedleRegrasp 手工专家 | `docs/roadmap.md:45` 明确“扩到 0–59 为 59/60”；最早见提交 `38650d83a461081e619f514a79d685d736fe4714`（2026-11-02）。`docs/surrol-baselines.md:30,76` 也保留区间/分母；`knowledge/surrol_bimanual.md:93` 将 measured 59/60 写入给模型的知识 | **40–59 已被项目开发评测覆盖**；不能再标未见。未找到该旧 60 局的完整逐 seed ledger，因此不声称已复验每局 | A |
| BC：NeedleReach、NeedlePick、GauzeRetrieve、PegTransfer、ECMReach | `results/bc/bc_<task>.json` 五份均记 `demos=100`；样本数、oracle SR、训练耗时及 BC 结果均存在。`repro/bc_oracle.py:37,44–45` 枚举 `seed + ep`；`:109,114,128` 默认 100 示范、seed 0 并传入采集。`docs/surrol-baselines.md:474,485` 的 NeedleReach/三个长任务命令未覆盖 seed；ECMReach 默认任务示例在文件头 | 文档命令按该实现执行会实际 reset **0–99**，覆盖全 40–79；强证据提示应作开发暴露处理。JSON 未记录采集 seed，ECMReach 缺对应完整启动命令，不能伪称五份都是逐 seed 直接证据 | B |
| HER+DEMO：NeedlePick、PegTransfer | `repro/train_her_demo.py:61,85–88` 从 `demo_seed + ep` 连续尝试，只留成功轨迹；`:451–452,504` 默认 100、demo seed 0。`results/rl/eval_NeedlePick_ddpg_{bc_1e5,bc_fix1e5,buffer_buf1e5}.json` 与 `eval_PegTransfer_ddpg_bc_1e5.json` 都记 **100 成功 / 100 attempts**；文档 `docs/surrol-baselines.md:494–505` 运行命令未覆盖 demo seed | 若按所记录配方，尝试范围正是 **0–99**，不是“随机 100 条”。结果的顶层 `seed=0` 是训练 seed，不可拿它冒充缺失的 `demo_seed`；因此仍标 B | B |
| 更早 SAC+DEMO 两份 | `eval_NeedlePick_bc_bc1e5.json`、`eval_PegTransfer_bc_bc1e5.json` 含 100 episodes，但没有 attempts | 仅作额外示范使用证据；不据缺失 attempts 推断恰好 100 个 reset | B（较弱） |
| `bc_oracle.py` 文件头 `--demos 150` | 是使用示例；本次看到的 BC 产物均为 100 | 不据此认定 100–149 已被使用 | C |

BC 代码与初始产物可追溯到 `4533fa4786eec1a473184fd0270e15eef3b8ca73`（2026-11-02）；三个长任务产物见 `90936c01b87bed959cbd529e1c9a000ed3bde03f`（2026-11-03）；HER+DEMO 代码/产物见 `07bbbe06783e8011c7afe5356ff77408bd721f06`（2026-11-03）。读取对应历史源码，`seed + ep`、默认 seed 0 的行为在那些版本已经存在，不是今日修改后倒推的实现。

`repro/surrol_compat.py:136–142` 会将传入 seed 设置到 NumPy 全局 RNG，然后执行底层环境 reset。这说明这些是环境 case 的播种路径，不只是训练器初始化编号。不过旧环境版本、初始化调用次序与今日协议不同；**相同整数 seed 不足以证明旧/新物理初态完全一样**。历史场景暴露和精确场景相等是两种问题，不能用后者未证实来重新宣称前者未发生。

### SAC / eval 起点的纠正

| 代码位置 | 实际含义 |
|---|---|
| `repro/train_sac_her.py:28,35` | `evaluate(..., seed=10000)`，每回合 reset `seed + ep`；默认 **不是 1000** |
| `repro/train_sac_her.py:132` | random baseline 显式起点 20000 |
| `repro/train_sac_her.py:146,206` | eval-only 和训练后评估显式起点 30000 |
| `repro/eval_sweep.py:50` | checkpoint sweep 显式起点 30000 |
| `repro/train_her_demo.py:586`；`repro/bc_oracle.py:75` | 训练后测试起点 30000 |
| `repro/train_sac_her.py:101` 的 `--seed` 与结果顶层 seed | SAC 训练初始化，不是被调用 evaluator 的场景起点 |

历史 diff 中没有发现这些路径曾把 evaluate 默认改为 1000。已有随机 baseline/训练后测试按所列调用来自 20000/30000 区间，而不是拟议 1000–1099。训练过程中 vector env 自动 reset 并未逐次以 episode ordinal 重新播种，不能把“第 1000 回合”当作 seed 1000。

## 搜索边界及指定副本

此前 2026-11-06 18:33:19 UTC 的当前树扫描覆盖 `runs/`、`results/`、`_internal/` 共 4067 个 JSON/JSONL，递归检查数值 `seed/seeds/trajectory_seed/eval_seed`；当时只有 0–9、解析错误 0。该扫描**遗漏了文档中的区间声明，以及示范采集由起点+数量隐含的 seeds**，所以其“无命中”不能作为 40–79 未用依据。本次已明确纠正。

本次另检查本地可达 Git 历史中的 `repro/`、`scripts/`、`docs/`、`results/`、README 的 seed/reset/range 相关文本与 1000–1099 数字，并检查历史 `runs/results` 的目标 seed case 路径。命中的 1000/1024/1060 等逐一按语义排除（预热步、batch、物理步、哈希、浮点数等）。未找到 SurRoL 1000–1099 的 case 结果或实际执行命令。没有扫描无关用户目录，也没有读取模型凭证。

| 指定位置 | 实际检查 | 结论/限制 |
|---|---|---|
| `E:/2026study/sim-lab/route-demos/rpent` | 指定目录内相关 `.py/.md/.json/.jsonl/.log/.yaml/.sh` 的 SurRoL/任务名搜索；排除 `.planner-venv`、checkpoints、`.git`。`source` HEAD `a744bd5f128ebef3cb8c6736cf7cd98adff681f1`；本地可达两个 shallow 提交分别为此 SHA 与 `d6daf3413dd203f44bbd4a9f3f08c19db0c2063c`，两个均查相关文本 | 没找到真实 SurRoL 记录。唯一文字命中在 `runs/10_swap4_seed2_a01/codex_10_swap_t4_s2.txt.stream.jsonl` 的内嵌 base64 图片，是随机字节片段，**不是 SurRoL 执行证据**。shallow 历史以前不在范围内 |
| `E:/2026study/sim-lab/route-demos/rvicl/rpent-pinned` | HEAD `d6daf3413dd203f44bbd4a9f3f08c19db0c2063c`；相同两个本地可达 shallow 提交及工作树的相关文本 | 未找到 SurRoL/相关任务运行证据；不能外推缺失历史 |
| `E:/2026study/sim-lab/rvicl/rpent-pinned` | 仅存在性核对 | 不存在；实际相关目录是上一行 |
| `E:/机器人` | 仅顶层目录清单 | 没有子项目目录，只有 camera snapshot 图像和脚本；未查看其内容，无需扩大到无关相机文件 |

相关副本里其它机器人任务的 seed 40、1000 即使存在，也不能算 SurRoL case 暴露。本次结论仅针对指定 SurRoL 任务/范围，不保证用户其它机器或未留存工作曾否使用相同 seeds。
