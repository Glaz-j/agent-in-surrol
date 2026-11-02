# Roadmap

目标：**SurRoL 10 个任务全部可评测**，并让 SurRoL 成为 PyRUA-Lean 的
一等公民（`--robot surrol` 能跑标准 play 流程），使结果可与
LIBERO / RoboCasa / RoboDojo 上的数字放在同一张表里。

当前：**3/10**（NeedleReach、NeedlePick、GauzeRetrieve）。

每个阶段都按同一个节奏验收：**先让官方 `get_oracle_action()` 跑通**
（证明 wrapper 没写错），**再写手工专家策略**（证明原语够用），
最后才交给 LLM。跳过 oracle 这一步，出问题时分不清是 wrapper 错还是策略错。

---

## ① PegTransfer 诊断 — 可能只是参数问题（0.5 天）

**现象**：能加载、能跑完，但专家策略在 50 / 60 / 80 / 100 步预算下都是 **0/6**。

**已知的机制差异**：这个任务的接触约束以**目标销钉**为参照

```python
return pose[0][2] > self.goal[2] + 0.01 * self.SCALING   # goal 是目标销钉位置
```

而另外三个任务是以**物体初始高度**为参照。也就是说必须靠摩擦把工件整段搬到
目标销钉上方，刚性约束才建立。

**做法**：单 seed 插桩，逐 phase 打印 `state().holding`、物体 z、`goal_dist`、
`jaw_opening_final`，判断失败点在"夹不住"还是"搬运中掉了"。

**验收**：专家策略 ≥ 8/10；若确认是摩擦搬运的机制问题，写进 `knowledge/surrol.md`
并降级为已知限制，不再阻塞后续阶段。

**产出**：`repro/code_as_action/diagnose_peg.py`、`docs/notes/peg-transfer.md`

---

## ② 双臂 PSM（0.5 天）

**覆盖**：NeedleRegrasp（`pitch` 模式）、BiPegTransfer（`yaw` 模式）

**关键事实**（容易踩坑）：

- `PsmsEnv.ACTION_SIZE = 10`，前 5 维是 psm1、后 5 维是 psm2，**每条动作同时驱动两条臂**；
- **`PsmsEnv.SCALING = 1.`**，不是 5。所以位移增益（`0.01 * SCALING`）和
  tip-EEF 偏移（`0.0102 * SCALING`）都比单臂任务小 5 倍；
- `NeedleRegrasp` 用 `pitch`：`action[3]` 写进的是俯仰角，不是偏航角，其余完全同构。

**接口**：`state(arm=0|1)`、`move_to(..., arm=0|1)`、`set_gripper(..., arm=0|1)`。
`pitch` 复用 yaw 的伺服代码，只换通道。

**验收**：oracle 通过 → 专家策略 ≥ 8/10。

---

## ③ ECM 运动层（0.5 天）

**覆盖**：ECMReach（`dmove`，3 维）、MisOrient（`droll`，1 维）

**关键事实**：

- `EcmEnv.ACTION_SIZE = 3`；`dmove` 直接改 RCM 平移，`action *= 0.01 * SCALING`；
- `droll` 是 `action *= np.deg2rad(3)` 后驱动关节 3，单维；
- ECM 是**内窥镜臂**，不是操作臂 —— 它没有夹爪，成功判据是相机位姿/朝向。

**接口**：`EcmRobot.move_delta(dx, dy, dz)`、`EcmRobot.roll(delta)`

**验收**：oracle 通过 → 专家策略 ≥ 8/10。

---

## ④ 图像管线（1 天，最贵）

**覆盖**：StaticTrack、ActiveTrack

**为什么是硬门槛**：这两个任务的 `achieved_goal` 不是坐标，而是**渲染掩膜的像素质心**

```python
_, mask = self.ecm.render_image()
in_view, centroids = get_centroid(mask, self.obj_id)
achieved_goal = np.array([centroids[0], centroids[1], self.ecm.wz])
```

没有渲染 + 分割，既观测不到目标，也判定不了成功。`ActiveTrack` 更进一步：
它不是 `GoalEnv`，用稠密奖励，没有 "done = success"。

**接口**：`image(camera)`、`centroid(obj_id)`；同时填上 `CAMERAS` /
`IMAGE_ARTIFACTS` / `ON_MOTION_IMAGES`，`primitives="no-vla"` 才第一次有意义。

**验收**：能复现官方 oracle 的 `homo_delta` 控制器（像素误差 → cVc 指令）。

---

## ⑤ 标准 PyRUA-Lean 接入（1.5–2 天）

| 要补的 | 内容 |
|---|---|
| 包内注册 | `pyrualean/surrol.py` 定义 `ADAPTER`，`robots.ROBOTS` 加 `"surrol"` |
| host 契约 | `Cell` / `add_cell_args` / `add_boot_args` / `cell_from_args` / `boot_options` / `boot` / `run_episode` / `dump_card` / `card_only` / `main` |
| agent loop | 接 `play_episode`，补 `finish(status, summary)`，打开 `max_attempts=3` 的修复循环 |
| 评估口径 | `evaluation/metrics.py`（`EpisodeMetrics`）+ `compare.py`（配对比较） |
| 生成重试 | `generate.py::_retries()` 的等价物 |

**验收**：`python -m pyrualean.play --robot surrol --arm cells --max-attempts 3`
能跑完一个 episode，且 `evaluation/compare.py` 能消费输出。

**顺带做**：把 `repro/code_as_action/` 提升为 `src/surrol_ca/` 包（现在不改是为了
不打断已验证的 29/30 流水线）。

---

## 时间线

| 阶段 | 估计 | 累计覆盖 |
|---|---|---|
| ① PegTransfer | 0.5 天 | 4/10 |
| ② 双臂 | 0.5 天 | 6/10 |
| ③ ECM 运动 | 0.5 天 | 8/10 |
| ④ 图像 | 1 天 | **10/10** |
| ⑤ 标准接入 | 1.5–2 天 | 可外部比较 |

合计约 **4–4.5 天**。