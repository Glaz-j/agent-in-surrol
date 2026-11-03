# 标准 agent loop：10 个任务 × 10 seeds = 100 局

这是阶段 ⑤ 的跑量证据。接口通不通由 `selftest_plugin` 证明；**这一份回答的是：
把 10 个任务原样交给真实 LLM，标准流程（沙箱写程序 → 调原语 → 看结果 → 自己修）
在每个任务上到底能过几成**。

产物全部在 [`runs/play/`](../runs/play/)，每局目录里有 `prompt.txt` / `calls.jsonl` /
`tool_turns.json` / `result.json` / 模型写的 `workspace/cell_*.py`，可以从头复算。

> 为什么是 10 seeds：单局成败不能和 RL/BC 的「50 个 episode 过 45 个」比。
> 分母是 1 时 95% 置信区间宽到 [0.21, 1.00]，任何结论都立不住。
> 10 seeds 下最窄也有 [0.72, 1.00]，才能说「这个任务基本能过」。

---

## 设置

| 项 | 值 |
|---|---|
| 运行时 | `python -m pyrualean.play --arm cells --runtime claude` |
| 模型 | `deepseek/deepseek-v4.1-flash`（`--model $ANTHROPIC_MODEL`） |
| 预算 | 单臂与 ECM **600 s / 40 tool turns**；双臂 **1200 s**（由上一轮的 1 局数据标定） |
| 反馈模式 | `--feedback rich`（原语状态 + ledger 一起返回） |
| 图像 | `--images on-motion`（ECM 任务在动作后附当前帧，PSM 无相机） |
| 重试保护 | `max_attempts=3`，但只在 **provider 在触碰机器人之前就崩溃**（429/传输错误）时触发，**不是**给模型三次解题机会。本期 104 局一次都没触发（`planner_attempts` 全为 1），所以口径与 RL 一致：一次尝试、50 步 |
| seeds | **0–9，每个任务 10 局**，共 **100 局** |
| 并行 | `--jobs 2`（4 核 CPU，两局一组） |

**重跑规则**（事先定好，不挑结果）：只有 `status=timeout`——即预算在模型走到
`finish` 之前就把进程掐了、属于**基础设施截断**而非策略失败——的 cell 重跑一次，
新旧两局都留在仓库里（旧目录加 `_timeout` 后缀，不进统计分母）。走到 `finish` 的
失败一律按失败记。

本轮触发过一次：`NeedleRegrasp` seed 9 在 1200 s 里只走了 1 个 tool turn、
0 个 env step（`sandbox_flags: ["probe:getattr", "probe:dir"]`，模型在 `getattr`
探测 API 上耗死）。重跑后走到 `finish` 并失败，按失败计。

---

## 结果

**100 局，84 局环境成功，总成功率 0.84（95% CI [0.76, 0.90]）**。
合计约 **17.0 M tokens**，均值 170 k/局。

| 任务 | robot | 预算 | n | 成功 | 成功率 | 95% CI | 均值 turns | 均值 steps | 均值 tokens |
|---|---|---|---|---|---|---|---|---|---|
| NeedleReach | surrol | 600 s | 10 | 10 | **1.00** | [0.72, 1.00] | 2.3 | 9.7 | 51 k |
| NeedlePick | surrol | 600 s | 10 | 10 | **1.00** | [0.72, 1.00] | 4.0 | 30.1 | 113 k |
| GauzeRetrieve | surrol | 600 s | 10 | 10 | **1.00** | [0.72, 1.00] | 3.2 | 31.2 | 99 k |
| PegTransfer | surrol | 600 s | 10 | 9 | **0.90** | [0.60, 0.98] | 3.7 | 36.0 | 143 k |
| NeedleRegrasp | surrol | 1200 s | 10 | 3 | **0.30** | [0.11, 0.60] | 7.4 | 39.6 | 715 k |
| BiPegTransfer | surrol | 1200 s | 10 | 2 | **0.20** | [0.06, 0.51] | 6.7 | 40.8 | 389 k |
| ECMReach | surrol_ecm | 600 s | 10 | 10 | **1.00** | [0.72, 1.00] | 2.3 | 6.8 | 44 k |
| MisOrient | surrol_ecm | 600 s | 10 | 10 | **1.00** | [0.72, 1.00] | 2.5 | 10.6 | 50 k |
| StaticTrack | surrol_ecm | 600 s | 10 | 10 | **1.00** | [0.72, 1.00] | 2.3 | 12.6 | 45 k |
| ActiveTrack | surrol_ecm | 600 s | 10 | 10 | **1.00** | [0.72, 1.00] | 2.7 | 500.0 | 52 k |

按原语形态分组，差距一目了然：

| 组 | 任务 | 局数 | 成功 | 成功率 |
|---|---|---|---|---|
| 单臂 PSM | NeedleReach · NeedlePick · GauzeRetrieve · PegTransfer | 40 | 39 | **0.975** |
| ECM 运动 | ECMReach · MisOrient | 20 | 20 | **1.00** |
| ECM 相机闭环 | StaticTrack · ActiveTrack | 20 | 20 | **1.00** |
| **双臂 PSM** | NeedleRegrasp · BiPegTransfer | 20 | **5** | **0.25** |

**一句话结论：这套接入在 8 个任务上是可靠的（79/80），在第 9、10 个（双臂）上不可靠（5/20）。**
而且双臂的失败不是随机的 —— 下面第三节会看到，7 次 NeedleRegrasp 失败里 6 次
死在同一个动作上。

---

## 与「10 个任务 × 1 局」的差别

上一轮每个任务只跑 1 局（seed 0），得到「一次通过 8/10、放宽预算后 9/10」。
10 seeds 之后真实数字是 **84/100**，两个双臂任务是 **3/10 与 2/10**。

这不是前一轮「算错了」，而是**单局的分辨率不够**：seed 0 上 NeedleRegrasp 那次
恰好是成功的，于是 1/1 读起来像「能过」。同一模型、同一 seed 再跑一次就不一定。
所以：

* 任何「某个任务 LLM 能做/不能做」的判断，必须至少 10 局；
* 报告 LLM 成功率时必须带分母，理由和 RL 那边写回合长度一样。

（上一轮 11 局的完整记录仍保留在 `runs/play/NeedleRegrasp_s0_b600/`、
`NeedleRegrasp_s0_b1200/`、`BiPegTransfer_s0_b600/` 三个目录里，不计入本轮分母。）

---

## 失败分析

抛出 provider 层面的偶发（1 次 `planner_error`，已重跑通过；1 次 `timeout`，
已按规则重跑）之后，**16 次失败全部是策略失败**，都有模型自己写的诊断，且
`calls.jsonl` 可以逐条印证。

### PegTransfer：1/10 失败 —— 搬运高度用了「持有后」的 `grasp_point`

第 4 个 seed 抓取成功（step 29，`holding=True`），但模型在抬起后又读了一次
`state().grasp_point` 来算搬运高度。这个值随工件一起上移了 `3.5*u`，再加一次
`3.5*u` 得到 **z = 3.888**，而可达上限约 **3.725**。臂顶在限位上烧掉剩下 21 步。

这是**知识卡片没写透**导致的，不是模型笨：卡片里 `high = g[2] + 3.5*u` 用对了
（`g` 是抓取前的读数），但没有明说「不要重读」。已补一条实测警告。

### NeedleRegrasp：7/10 失败 —— 6 次死在「交接」这一个动作上

| seed | 步数 | 失败点 |
|---|---|---|
| 0 | 42 | 交接抬升只有 0.03，低于约束激活阈值，针没被刚性固定，松手即掉 |
| 4 | 41 | 给 psm2 让位时把针从 psm1 爪里撞掉，落到托盘 z=3.384 |
| 5 | 44 | psm2 抓住并抬起后，针绕端点旋转掉落 z=3.384 |
| 6 | 50 | psm2 下降差 1 mm、针下垂 5 mm → 单指接触，`_activate` 没触发 |
| 7 | 36 | psm1 的爪 6 步只开到 0.429，撤退时继续拖针并撬开 psm2 的爪 |
| 8 | 48 | psm2 空夹（`jaw_opening` 全闭） |
| 9 | 42 | psm2 确实夹住了（jaw 0.155），psm1 一松开针就掉 |

**共同点是不可恢复**：针一旦掉到托盘（z≈3.384），双臂的可达下限是 z≈3.526，
够不着，剩下的步数只能认输。所以这个任务的容错是 0 —— 一次交接失误即终局。

成功的那 3 局（s1/s2/s3）有一个共同特征：都在 26–37 步内完成，且 psm2 是从
正上方下降到 `link1` 上闭爪的。专家策略在这个任务上是 **59/60**，说明原语完全够用，
差的是模型对「先闭新爪、再松旧爪、且抬够高度」这条时序的稳定执行。

### BiPegTransfer：8/10 失败 —— 搬运段掉件

| seed | 步数 | 失败点 |
|---|---|---|
| 0 | 34 | 横向搬运中滑出，落回 psm1 够不到的一侧（y=-0.152） |
| 2 | 50 | 交接时 psm1 下降差 0.0246，且该姿态下 yaw 转不动（差 38°），空夹 |
| 3 | 36 | 抬升只有 0.10（配方要 0.15），两次搬运都掉 |
| 4 | 46 | 从未夹住：jaw 伺服比文档慢，开合各需 10+ 步 |
| 5 | 38 | psm1 闭爪后 `holding` 一直是 False，psm2 一松就掉 |
| 7 | 50 | 夹住了也搬到了，但在搬运高度松手 → 撞销钉弹开（`goal_dist` 0.0535） |
| 8 | 35 | 0.7 倍速搬运（12 步走 0.18）仍然滑出 |
| 9 | 50 | 交接完成但没先退 psm2 就开搬，被张开的爪刮掉 |

四条都指向同一件事：**搬运与交接这一段的执行纪律**（抬够高度、降速、先退后搬）。
知识卡片里六条全写了 —— 包括第 6 节明说「psm2 必须**向上**退，向下退会把杆刮掉」。
模型读完 37 KB 的知识卡片后，在 6–9 个 tool turn 的长程序里**没有稳定执行这些约束**。

这比「知识没写」麻烦：**写清楚 ≠ 做对**，是当前 code-as-action 在这类双臂时序任务上的
真实上限。

### 一个附带发现：模型会自己给出正确的修复方案

失败的局几乎都带有可执行的整改建议，例如 PegTransfer s4：

> Fix for a rerun: freeze the carry height from the pre-lift grasp point (z≈3.713).

以及 BiPegTransfer s3：

> the 0.10 lift left the block only ~0.02 above the rigid-grasp threshold …
> whereas the measured recipe needs a 0.15 (3.0*unit) lift.

也就是说模型**诊断对了、也没机会重来** —— 50 步的回合预算在双臂上只够一次半尝试。
这提示下一步不是改 prompt，而是给双臂任务更长的回合预算，或者允许回合内重置。

---

## 模型接入路径与可用性

跑量之外，有两件事对复现很关键，写在这里以免误解。

### 调用链

```
play_suite.py ──subprocess──> python -m pyrualean.play --runtime claude
                                   --model deepseek/deepseek-v4.1-flash
   └─ pyrualean/play.py::play_episode
        └─ _agent_environment(runtime="claude")   # 白名单放行 7 个变量
             └─ claude_runtime.build_options      # ClaudeAgentOptions(model=…, env=…)
                  └─ claude_agent_sdk.query()     # PATH 无 claude → 用 SDK 自带二进制
                       └─ <site-packages>/claude_agent_sdk/_bundled/claude  (v2.1.316)
                            └─ HTTPS → https://wisusage.atominnolab.com
```

* `result.json → host.claude_cli` 记的就是 `"bundled"`，版本由
  `claude_agent_sdk==0.2.176` 钉住，不随机器 PATH 变化。
* 机器人一侧不出网：`claude` 通过 `127.0.0.1:<随机端口>/mcp/` 调同进程里的
  `pyrualean.mcp_server`（uvicorn 后台线程，`host="127.0.0.1", port=0`），
  再由 toolkit 驱动本机 PyBullet。外发的只有 prompt、知识卡片、tool 返回文本
  和 ECM 相机帧。

### 凭证与计费

平台网关（`https://wisusage.atominnolab.com`）用一枚 **平台签发的 JWT** 认证
（`ANTHROPIC_AUTH_TOKEN` 与 `WISMODEL_API_KEY` 同值），头上带
`x-wisusage-context: <会话 id>`。所以请求记在平台这一侧的 usage 上，
不落任何个人账户。

`generation.model_usage` 里的 **`costUSD` 不是账单**：那是 Claude Code CLI
本地查价目表算出来的估计值，而 `deepseek/deepseek-v4.1-flash` 在它的表里没有
对应行 —— 同一份记录写着 `"costBasis": "unknown"`（102 局全部如此）。
引用成本请看 token 数，不要引用美元数。

### 可用模型只有这一个

网关**不提供模型目录**：`/v1/models`、`/v1/openrouter/models` 全部 404；
直接在 shell 里 POST `/v1/messages` 会被 `409 no open gateway turn for this
context` 挡住 —— 请求只能从 agent runtime 里发出。

模型可用性由平台侧的价目/白名单决定，不在名单里的模型返回
`400 unknown or unpriced model`。实测 8 个候选（`runs/model-probe/`）：

| 模型 id | 结果 |
|---|---|
| `deepseek/deepseek-v4.1-flash` | ✅ 100 局全部正常 |
| `deepseek/deepseek-v4.1` · `-v4.1-pro` · `-v4` · `-chat` · `-reasoner` | ❌ 400 |
| `openai/gpt-5.5` · `qwen/qwen3.8-27b` | ❌ 400 |
| `deepseek-v4.1-flash`（去掉 vendor 前缀） | ❌ 400 |

最后一行说明是**精确字符串白名单**，不是前缀匹配。所以要换更强的模型重跑，
代码层面确实只需改 `--model`，但**能否换成取决于平台侧先开通** —— 这一项
不是本仓库能决定的。

本环境里还能看到 `openai/gpt-5.4-image-2`、`google/gemini-3.1-flash-image`
（走 `/v1/openrouter/image` 图像通道）和 `qlm/*`（web search 的匹配模式），
它们都不是 `/v1/messages` 的对话模型，与本文的实验无关。

## 复现

```bash
export PYTHONPATH=$PWD:resources/external/PyRUA-Lean-main/src
envs/surrol-py311/bin/python -m repro.pyrualean_plugin.install

# 全部 100 局：8 个任务 600 s，双臂 1200 s（脚本已按预算分两批）
bash scripts/run-play-seeds.sh

# 或者手动分批
envs/surrol-py311/bin/python -m repro.code_as_action.play_suite \
    --tasks NeedleReach NeedlePick GauzeRetrieve PegTransfer \
            ECMReach MisOrient StaticTrack ActiveTrack \
    --seeds 0-9 --budget-s 600 --jobs 2 --resume
envs/surrol-py311/bin/python -m repro.code_as_action.play_suite \
    --tasks NeedleRegrasp BiPegTransfer \
    --seeds 0-9 --budget-s 1200 --jobs 2 --resume

# 出分任务成功率 + Wilson 区间
envs/surrol-py311/bin/python -m repro.code_as_action.play_stats
```

`play_suite` 一局一个子进程（PyBullet 的仿真状态和 `os.chdir(workspace)` 都是
进程级的），跑完把 `*_events.jsonl` 压成 `.gz`——SDK 的流式事件是 token 级的，
单局能写 10 MB，压缩后约 1 MB（100 局合计约 60 MB → 20 MB）。

`play_stats.py` 与 `play_suite --summary-only` 用同一套历史标记
（`_b600` / `_b1200` / `_timeout`）把非统一口径的目录排除在分母外。

---

## 结论

* **8 个任务上这套接入是可靠的**：79/80（单臂 39/40、ECM 40/40），
  任何一个任务单独看都在 [0.60, 1.00] 以上。
* **双臂是真实短板，且是系统性的**：5/20，7 次 NeedleRegrasp 失败里 6 次死在
  交接动作，8 次 BiPegTransfer 失败里 4 次死在搬运掉件。同一套原语上专家策略是
  98/100，所以瓶颈在模型执行长时序程序的纪律，不在接口。
* **失败可诊断**：16 次策略失败每一局都有模型自己写的根因，`calls.jsonl` 能逐条对上。
* **单局结论不可靠**：上一轮 9/10 的印象，10 seeds 之后是 84/100。分母必须写出来。

与 SurRoL 其它方法的横向对照见 [surrol-baselines.md](surrol-baselines.md)。