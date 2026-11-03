# Roadmap

目标：**SurRoL 10 个任务全部可评测**，并让 SurRoL 成为 PyRUA-Lean 的
一等公民（`--robot surrol` 能跑标准 play 流程），使结果可与
LIBERO / RoboCasa / RoboDojo 上的数字放在同一张表里。

当前：**10/10**（NeedleReach、NeedlePick、GauzeRetrieve、PegTransfer、
NeedleRegrasp、BiPegTransfer、ECMReach、MisOrient、StaticTrack、ActiveTrack）。

每个阶段都按同一个节奏验收：**先让官方 `get_oracle_action()` 跑通**
（证明 wrapper 没写错），**再写手工专家策略**（证明原语够用），
最后才交给 LLM。跳过 oracle 这一步，出问题时分不清是 wrapper 错还是策略错。

---

## ① PegTransfer 诊断 — ✅ 完成（0.5 天）

**结论**：不是预算问题，是**松手点算错了**，外加**不该下放**。

两个实测事实：

1. `desired_goal` 是目标**销钉**坐标，而成功判据读的是工件 link1，两者相差一个恒定
   的 `link1 - base` 偏移（模长 0.025，正好等于成功容差）。照 `desired_goal` 松手
   稳定偏出容差 —— 实测 **0/10**；加上偏移 **10/10**。
2. 工件要**落**到销钉上：下放到 goal_z 会撞销钉把工件顶掉（`diagnose_peg` 里能看到
   `holding` 从 True 变 False、工件 z 掉回板面）。改为在搬运高度松手即可。

**修复**：适配层新增 `State.place_point`（PegTransfer 自动带上该偏移），
`selftest_policy` 在 `place_point != desired_goal` 时跳过最后的下放。

**验收**：专家策略 **10/10**（34–47 步）；另外三个任务无退化，四任务合计 **40/40**。

**产出**：`repro/code_as_action/diagnose_peg.py`、`peg_search.py`、`trace_oracle_peg.py`

---

## ② 双臂 PSM — ✅ 完成（0.5 天）

**覆盖**：NeedleRegrasp（`pitch` 模式）、BiPegTransfer（`yaw` 模式）

**验收**：先让官方 `get_oracle_action()` 跑通，再让专家策略在同 seed 区间上不低于它。

| 任务 | oracle（seed 0-19） | 专家策略 |
|---|---|---|
| NeedleRegrasp | 18/20（seed 3、10 失败） | **20/20**（33–39 步）；扩到 0-59 为 **59/60** |
| BiPegTransfer | 18/20（seed 4、5 失败） | **19/20**（35–50 步）；扩到 0-39 为 **39/40** |

两个任务都**超过**同区间的官方 oracle，说明失败的那几格是任务自带的接触噪声
（SurRoL 源码里 `NeedlePick` 就留着 `# TODO: grasp is sometimes not stable`）。

**关键事实**（全部实测，容易踩坑）：

- `PsmsEnv.ACTION_SIZE = 10`，前 5 维给 psm1、后 5 维给 psm2，**一条动作同时驱动
  两条臂**。所以 `move_to_both` 不是优化项，是预算必需项：串行搬两条臂在 50 步里
  根本走不完。
- `PsmsEnv.SCALING = 5.`，和单臂一样。**上一版这里写的「`PsmsEnv.SCALING = 1.`，
  不是 5」是错的**：`PsmsEnv` 的类属性确实写着 1，但两个任务子类都重写成 5，而
  实际用的是子类。位移增益仍是 `0.01 * SCALING = 0.05`。
- 整个环境只有**一个** `_activated` 和**一个**刚性约束。`_activate(i)` 只在
  `_activated < 0` 时生效，所以交接必须**先闭新爪、再松旧爪** —— 反了新臂永远
  接不上，工件在旧爪松开那一刻直接掉。
- `_activate` 还要求 6、7 **两根手指都有接触点**。只碰到一侧时它静默失败
  （`holding` 一直 False），外部看不到任何报错。
- `_step_callback` 一旦发现 6/7 号 link 与工件失去接触就 `_release`。所以「抓不稳」
  大多不是没夹住，而是夹住之后又被后续动作蹭掉了。
- `NeedleRegrasp` 用 `pitch`：`action[3]` 写进的是俯仰角而非偏航角，其余完全同构。

**接口**：`state(arm=)`、`move_to(..., arm=, target_yaw=|target_pitch=)`、
`set_gripper(..., arm=)`、新增 `move_to_both(xyz0, grip0, xyz1, grip1,
target_angle0=, target_angle1=)`。

**四条按收益排序的教训**：

1. **闭爪前把爪子的偏航对到工件的偏航**（`target_yaw=state(arm).object_yaw`）。
   BiPegTransfer 的方块是随 seed 随机偏航 ±30° 的长条，不对齐时两指斜着夹上去，
   一搬就滑：不传 `target_yaw` 是 **0/10**，传了立刻 **7/10**，其余不变。官方 wp
   里的 `yaw2 = orn2[2]` 就是这个意思。
2. **让持有方把工件送进另一只手**，而不是空手横过去找。张开的爪横向接近时会把
   工件从对方爪里顶出去（实测 3–7 次丢 1 次，丢之后工件落回台面）。官方 wp0 就是
   让 psm1 第一步就停在交接点上方、全程不动。
3. **进场必须从正上方**：先抬 `0.16 unit` 再垂直下探。横向平插会把工件推移 5–10 cm。
4. **松爪后往上退，不能往下**。往下退时张开的爪停在工件同一高度，持有方把工件
   拖走时会蹭到它，实测交付点偏 5–30 cm；往上退 1.2 unit 就干净了。

**工作区边界**（计划交接点时必须先看）：psm1 `y ∈ [0, 0.25]`（tip 实测下限 -0.02）、
psm2 `y ∈ [-0.25, 0]`、两臂 `z ≤ 3.725`。目标一旦越界，`move_to` 不会裁剪，
只会顶到边界、白烧满 `max_steps`（退让目标超 1 cm 就白烧 6 步）。

**产出**：`repro/code_as_action/selftest_bimanual.py`、`trace_oracle_bimanual.py`、
`bimanual_probe.py`、`knowledge/surrol_bimanual.md`

---

## ③ ECM 运动 — ✅ 完成（0.5 天）

**覆盖**：ECMReach（`dmove`，3 维）、MisOrient（`droll`，1 维）

ECM 是**内窥镜臂**，不是操作臂：4 个关节（2 转动 + 1 插入 + 1 转动），末端是
相机，没有夹爪、没有 `holding`、没有工件。所以它是**独立的 robot 类**
`EcmRobot`，不复用 `SurrolRobot`。

| 任务 | 官方 oracle（seed 0-19） | 专家策略（seed 0-39） | 专家步数 |
|---|---|---|---|
| ECMReach | 20/20（10–49 步） | **40/40** | 2–12 |
| MisOrient | 16/20（4–50 步，13/14/16/6 失败） | **40/40** | 4–20 |

**接口**：`EcmRobot.state()`、`move_to(xyz)`、`roll_to(deg)`、`roll_by(deg)`。
`state().mode` 说明这个任务用哪一半（`"move"` / `"roll"`），调错一半直接报错。

四条实测出来的事实：

1. **`action` 不是世界系的轴**。`dmove` 改的是 **RCM 系**的平移，而 RCM 系相对
   世界系转了 30°（`POSE_ECM`）：`action[0]` 指向世界 `-y`，`action[1]` 指向
   `(0.86, 0, -0.51)`，`action[2]` 指向 `(0.49, 0, 0.87)`。所以 `move_to` 必须
   先算出目标的世界位移，再乘 `wTr[:3,:3].T` 转回 RCM 系，不能直接按轴发。
2. **一步只走 commanded 的 87%**。PyBullet 的位置控制器在 0.1 s 内走不满目标
   增量（实测 `action=1` 只产生 8.7 mm 位移）。因为 `move_to` 是闭环的，这只
   影响速度不影响精度；但「1 单位 = 1 cm」的文档说法要按实测校准。
3. **`MisOrient` 的 `misorientation` 与 roll 角差一个每 seed 都不同的常数**。
   其它三个关节是随机初始化的，相机姿态一起变：实测 seed 0 差 -0.66°、seed 4
   差 -4.48°、seed 5 差 +5.49°。所以 `roll_to(0)` 是错的，必须标定。
4. **但斜率恒为 -1.000**（纯 roll 关节的几何必然；实测 -0.9993）。一次 +6° 探针
   就能解出「转到哪里 mis=0」，2 步标定 + 一次绝对定位就收敛。官方 oracle 只会
   朝减小 `|mis|` 的方向每步走 0.9°，初始 roll 偏 45° 时就走不完 —— 16/20。

单位上还有一个坑：`misorientation` 是**弧度**、`roll_deg` 是**度**，两者相除
会得到一个 0.017 的「斜率」，再拿它去除弧度会多转 57 倍。第一版专家策略就栽在
这里（0/10，`goal_dist` 反而变大）。必须先 `math.degrees()` 统一再相除。

**产出**：`repro/code_as_action/surrol_ecm_adapter.py`、`selftest_ecm.py`、
`ecm_probe.py`、`knowledge/surrol_ecm.md`

---

## ④ 图像管线 — ✅ 完成（1 天，最贵）

**覆盖**：StaticTrack、ActiveTrack

**为什么是硬门槛**：这两个任务的 `achieved_goal` 不是坐标，而是**渲染掩膜的像素质心**

```python
_, mask = self.ecm.render_image()
in_view, centroids = get_centroid(mask, self.obj_id)
achieved_goal = np.array([centroids[0], centroids[1], self.ecm.wz])
```

没有渲染 + 分割，既观测不到目标，也判定不了成功。`ActiveTrack` 更进一步：
它不是 `GoalEnv`，用稠密奖励，`info['is_success']` 恒为 0，`done=True` 表示
**跟丢**（目标跑出视野）。

**接口**：`look()`、`image(camera="endoscope")`、`cvc(pan, tilt, dolly)`、
`track(steps, tol_px, target_ndc)`；`CAMERAS` / `IMAGE_ARTIFACTS` /
`ON_MOTION_IMAGES` 同时填上。`look` / `image` **不消耗步数** —— 这两个任务本来
就每步渲染，帧被缓存下来，再读一次是免费的。

五条实测事实：

1. **一个 `cvc` 单位 ≈ 0.045 NDC ≈ 5.8 px**（pan 0.0473、tilt 0.0420、dolly
   0.0004）。pan/tilt **都是正号**：正指令把质心推向 +u / +v。dolly 沿光轴
   平移，对质心无效。
2. **1 NDC = 128 px**（`(cX - W/2)/(W/2)`，256×256 帧）。官方 `homo_delta`
   以及它打印的 `Pixel error` 用的是 `* 256`，是**半像素**单位，和真像素差
   2 倍 —— 全仓库统一用真像素。
3. **StaticTrack 的成功阈值是 0.01 NDC = 1.28 px**。`_is_success` 里的
   `misori = |ag[2] - ag[2]|` 恒为 0，所以 `wz` 不参与判分；`goal_dist` 也只能
   取前两维（第三位是 `ecm.wz`，恒 ≥ 0.05）。
4. **ActiveTrack 不可复现**：`Trajectory(..., seed=None)` 调 `np.random.seed(None)`，
   用系统熵重种全局 RNG。同 seed=0 连跑三次，初始误差 98.5 / 106.1 / 87.3 px。
   所以这个任务的 seed 只是名义上的，结果要按重复次数统计。
5. **目标可以一开始就在视野外**（StaticTrack seed 4 的质心 1.279 NDC）。
   `look().in_view` 为 False 时数值来自世界坐标投影，可以超过 ±1，照着转即可。

**控制器**：比例 + 速度前馈

```
a = clip(0.9 * err / 0.045 - v̂ / 0.045, -1, 1)        v̂ = Δc - 0.045 * a_prev
```

质心每步位移是 `0.045*a + v_target`，把上一帧指令本该造成的位移减掉，剩下的
就是目标自己的像面速度。纯比例项永远落后目标一步，这一项把滞后补上。实测
（4 条 pin 住的轨迹，各 200 步）：ff 0.0 → 6.59 px、0.5 → 4.71、**1.0 → 3.19**、
1.5 → 4.53（开始过冲）。

**验收**：

| 任务 | 官方 oracle | 专家策略 |
|---|---|---|
| StaticTrack | 9/10（seed 0-9，seed 6 失败） | **40/40**（3–22 步，中位 14） |
| ActiveTrack | 10/10 survived，mean **5.61 px** | **10/10 survived**，mean **2.07 px**（0.72–3.63） |

ActiveTrack 不可复现，所以上面两组是**各自独立**的 10 次。更严格的一组对照把
`np.random.seed(None)` 固定住，让两者跑**同一条轨迹**（`track_probe.py`）：4 条
轨迹上 oracle 平均 **4.90 px**、`track()` **1.60 px**，都跟到底（0/4 丢失）。
也就是说，在完全相同的输入上，这套控制器比官方 oracle 准 3 倍。

**产出**：`selftest_track.py`、`track_probe.py`、`knowledge/surrol_track.md`

---

## ⑤ 标准 PyRUA-Lean 接入（✅ 完成）

目标：`python -m pyrualean.play --robot surrol` 能跑完一局，且输出能被
`evaluation/metrics.py` / `compare.py` 直接消费。

| 要补的 | 落地 |
|---|---|
| 包内注册 | `pyrualean/surrol.py`（PSM）、`pyrualean/surrol_ecm.py`（ECM）各定义 `ADAPTER`，`robots.ROBOTS` 追加两项 |
| host 契约 | `pyrualean/hosts/surrol_native.py`：`Cell` / `add_cell_args` / `add_boot_args` / `cell_from_args` / `boot_options` / `boot` / `make_backend` / `dump_card` / `run_episode` / `card_only` / `main` |
| agent loop | `boot()` 返回 `(backend, [])`，`play.py::_make_backend` 优先用 `make_backend`；`finish(status, summary)` 是 toolkit 自带原语；`play_episode(max_attempts=3)` 是 **provider 崩溃重试**，不是多轮修复 |
| 评估口径 | `run_episode` 写 `pyrualean-episode-v2` 的 `result.json`，`load_episode_result` / `summarize` / `compare_metric_files` 直接可读 |
| 生成重试 | 由 agent loop 承担：每次重试都是新的一轮 LLM 调用，不需要另写 `_retries()` 等价物 |

**为什么 ECM 是第二个 robot**：一个 `RobotAdapter` 只带一个机器人类，而 PSM 与 ECM
的原语集合没有交集，于是拆成 `surrol`（6 个 PSM 任务）与 `surrol_ecm`（4 个 ECM
任务）。两个 robot 共用同一个 host，`--task` 决定用哪个。

**不改上游源码树**：插件的真身在 `repro/pyrualean_plugin/`。
`python -m repro.pyrualean_plugin.install` 把它幂等拷贝进
`resources/external/PyRUA-Lean-main/src/pyrualean/`，`--check` 只比对不写，
退出码 1 表示「未安装或已过期」。第三方树被 `.gitignore` 忽略，不会误提交。

**验收证据**（本机实测）：

| 检查 | 命令 | 结果 |
|---|---|---|
| 安装幂等 | `python -m repro.pyrualean_plugin.install` 后 `... --check` | 退出码 0 |
| card | `python -m pyrualean.hosts.surrol_native card --task NeedlePick` | 5 条 facts + `card.json`；StaticTrack 另存 14 KB 内窥镜帧 |
| 专家局 | `python -m pyrualean.hosts.surrol_native run --task ECMReach --policy p.py` | `success`，10 步 |
| 真实 LLM · ECM | `python -m pyrualean.play --robot surrol_ecm --arm cells --task ECMReach --runtime claude` | `completed`，`environment_success=true`，3 tool turns，4 env steps |
| 真实 LLM · PSM | `python -m pyrualean.play --robot surrol --arm cells --task NeedleReach --runtime claude` | `completed`，`environment_success=true`，6 步 |
| 三种后端形态 | `python -m repro.code_as_action.selftest_plugin` | NeedleReach / ECMReach / StaticTrack **3/3**；`summarize()` → `native_sr=1.0`，`mean_env_steps=12.7` |
| 10 任务 × 10 seeds 真实 LLM | `python -m repro.code_as_action.play_suite --seeds 0-9` | **84/100**（单臂 39/40 · ECM 40/40 · 双臂 **5/20**）。见 [play-runs.md](play-runs.md) |
| 分任务成功率 + 区间 | `python -m repro.code_as_action.play_stats` | 每任务 10 局，Wilson 95% CI；最窄 [0.72, 1.00]，双臂 [0.11, 0.60] / [0.06, 0.51] |
| 补测 RL/BC 覆盖 | `python -m repro.train_sac_her --task GauzeRetrieve --steps 100000 --run-tag 1e5` | 三个长时序单臂任务：SAC+HER 25k 与 **1e5** 均 **0/50**，BC **0/30**（训练 MSE 低 → 闭环失效）。诊断与口径见 [surrol-baselines.md](surrol-baselines.md) |
| 补测官方 HER+DEMO 配方 | `python -m repro.train_her_demo --task NeedlePick --algo ddpg --demo-mode bc` | NeedlePick / PegTransfer 各四种变体、1e5 步，全部 **0/50**；官方论文同任务 **81.3±1.5%**。差的四处口径见 [surrol-baselines.md](surrol-baselines.md) 的「三·二」 |
| 配对比较 | `compare_metric_files([...])` | 能解析我们写出的 episode（`unmatched_keys` 列出它们）；缺 rpent 一侧时按设计判 `pairing.valid=false` |

**注意**：`play.py` **没有** `--max-attempts` 这个 CLI 参数 —— `play_episode()` 的
`max_attempts` 关键字默认就是 3；它只处理「provider 在第一次 tool call 之前
就崩」这一种情况，本期 104 局一次都没触发。

**跑量结论**（100 局）：标准 loop 在 10 个任务上都能跑通，没有一局因接口/host/
评估链路崩掉。分三层：

* **单臂 + ECM 八个任务：79/80** —— 接入层面已经没有可见缺陷。
* **双臂两个任务：5/20** —— 不是原语不够（同一套原语上专家是 98/100），是模型
  执行长时序程序的纪律不足：7 次 NeedleRegrasp 失败里 6 次死在「交接」这一个
  动作，8 次 BiPegTransfer 失败里 4 次死在搬运掉件。
* **单局结论不可靠** —— 上一轮 seed 0 单局读出来像 9/10，10 seeds 之后是 84/100。

详见 [play-runs.md](play-runs.md)，与其它方法的对照见
[surrol-baselines.md](surrol-baselines.md)。

**顺带做**：把 `repro/code_as_action/` 提升为 `src/surrol_ca/` 包 —— 仍未做，
理由同上（不打断已验证的 29/30 流水线）。

---

## 时间线

| 阶段 | 估计 | 累计覆盖 |
|---|---|---|
| ① PegTransfer | ✅ 完成 | 4/10 |
| ② 双臂 | ✅ 完成 | 6/10 |
| ③ ECM 运动 | ✅ 完成 | 8/10 |
| ④ 图像 | ✅ 完成 | **10/10** |
| ⑤ 标准接入 | ✅ 完成 | 可外部比较 |

合计约 **4–4.5 天**。