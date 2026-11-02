"""手工专家策略：验证 ECM 运动层原语足以完成两个 ECM 运动任务。

和 ``selftest_policy.py`` / ``selftest_bimanual.py`` 同一个用途，换一只臂：

    给定 ``state()`` / ``move_to`` / ``roll_to`` / ``roll_by`` 这几个原语，
    一个称职的程序员能不能在 50 步内完成 ECMReach 与 MisOrient？

两个任务的原语面完全不同，所以两条策略也完全不同：

* ``ECMReach``（``mode="move"``）：``state().achieved_goal`` 就是末端位置，
  ``state().desired_goal`` 就是目标点，``move_to`` 直接伺服过去。难点只有
  「一步能走多远」——官方 oracle 每步只走 2 mm，工作区对角线 17 cm，所以它
  最慢的 seed 要 49 步，差点超时。这里走满速（``step_clip = 0.01``），
  同样的距离 5-19 步就够。

* ``MisOrient``（``mode="roll"``）：只有一个 roll 关节能动，任务打分的
  ``misorientation`` 和 roll 角之间差一个**未知常数**，而且这个常数每个
  seed 都不一样（实测 seed 0 差 -0.66°、seed 4 差 -4.48°、seed 5 差 +5.49°）。
  所以必须标定，不能写死。好在实测斜率恒为 -1.000：

      mis_after - mis_before = -(roll_after - roll_before)

  于是「探一下 +6°，量出斜率，再线性外推到 mis=0」三步就能算出目标 roll。
  官方 oracle 每步只转 0.3×3° = 0.9°，初始 roll 最多偏 45°，所以它最慢的
  seed 要 44 步、还有 1/10 会超时；这里每步转满 3°，5-13 步收敛。

用法::

    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_ecm
    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_ecm --task MisOrient --seeds 0-9
    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_ecm --verbose
"""

from __future__ import annotations

import argparse
import json
import math
import time
from typing import Any

from pyrualean._backend import EpisodeFinished

from .surrol_ecm_adapter import EcmBackend, EcmRobot

TASKS = ("ECMReach", "MisOrient")


def expert_ecm_reach(robo: EcmRobot, log: dict[str, Any]) -> None:
    """把内窥镜末端送到 ``desired_goal``。

    这个任务的 ``achieved_goal`` 就是末端（EEF link 4）位置，``desired_goal``
    就是目标点，所以策略本身只有一句 ``move_to``。值得写下来的是三个数字：

    1. **走满速**。官方 oracle 的 action 只给 0.2（= 2 mm/步），因为它用的是
       通用伺服式脚本；ECM 上没有任何东西会被甩掉，``step_clip`` 直接给到
       单步上限 0.01 即可，同样距离步数少 5 倍。最慢的 seed 1 官方要 49 步，
       这里 19 步。
    2. **``tol`` 要小于 ``success_radius``**。ECMReach 的成功半径是 0.005，
       默认 tol 取它的 1/5（1 mm）。用默认的 1 mm 会在离目标 3 mm 处被
       success 提前截断（``reached=False`` 但 ``success=True``），这不是失败。
    3. **不要绕着障碍走**。ECM 绕固定的远心点转动，两点之间的真实轨迹是弧线，
       但 ``move_to`` 每步都重新解 IK，所以直线目标就够，不要手写分段。
    """

    st = robo.state()
    log["start"] = {
        "eef": [round(v, 4) for v in st.eef_pos],
        "goal_dist": round(st.goal_dist, 5),
        "success_radius": st.success_radius,
    }
    target = list(st.desired_goal)
    mv = robo.move_to(
        target,
        step_clip=0.01 * st.world_scale,
        tol=0.2 * st.success_radius,
        max_steps=40,
    )
    log["move"] = {
        "reached": mv.reached,
        "final_dist": round(mv.final_dist, 5),
        "steps_used": mv.steps_used,
    }


def expert_misorient(robo: EcmRobot, log: dict[str, Any]) -> None:
    """把 ``misorientation`` 压到 0。

    只有 roll 关节能动，而任务打分的是「画面歪了多少」——两者差一个未知常数。
    做法是**一次探针 + 一次线性外推**：

    1. ``roll_by(+6°)``，记下 ``misorientation`` 变化了多少、roll 变了多少。
       实测两者严格是 -1 倍关系（纯 roll 关节的几何必然），所以斜率不用猜。
    2. ``roll_to(roll - mis / slope)`` 就是让 mis=0 的 roll 角。
    3. 由于末端还有 0.08 的伺服残差，再补一轮同样的标定-外推，确保落进
       ``success_radius``（0.01 rad ≈ 0.57°）。

    为什么不能写死「roll 到 0 度」：``misorientation`` 的零点对应的 roll 角
    每个 seed 都不同（实测 -4.5° 到 +5.5°），因为其它三个关节是随机初始化的，
    相机姿态一起变了。

    为什么不能只用「朝减小 |mis| 的方向小步走」：那样要十几步才收敛，而且
    在 |mis| 接近 0 时符号会抖。标定只要 2 步，得到的解是解析的。
    """

    st = robo.state()
    log["start"] = {
        "mis_deg": round(math.degrees(st.misorientation or 0.0), 3),
        "roll_deg": round(st.roll_deg, 3),
        "goal_dist": round(st.goal_dist, 5),
    }
    if st.goal_dist <= st.success_radius:
        return

    probe_deg = 6.0
    round_logs: list[dict[str, Any]] = []
    for _ in range(3):
        before = robo.state()
        if before.goal_dist <= before.success_radius:
            break
        probe = robo.roll_by(probe_deg, max_steps=8)
        if probe.terminated:
            break
        after = robo.state()
        if after.misorientation is None:
            break
        # 两边都要换成同一个单位（度）再相除：misorientation 是弧度、
        # roll_deg 是度，直接相除会得到一个 rad/deg 的「斜率」，量级 0.017，
        # 后面拿它去除弧度就会多转 57 倍。
        d_mis_deg = math.degrees(after.misorientation - (before.misorientation or 0.0))
        d_roll = after.roll_deg - before.roll_deg
        # 斜率应该正好是 -1；量出来的值只在数值异常时兜底。
        slope = d_mis_deg / d_roll if abs(d_roll) > 1e-6 else -1.0
        if not (-1.2 < slope < -0.8):
            slope = -1.0
        target = after.roll_deg - math.degrees(after.misorientation) / slope
        move = robo.roll_to(target, max_steps=30)
        visited = {
            "slope": round(slope, 4),
            "probe_deg": probe_deg,
            "target_deg": round(target, 3),
            "reached": move.reached,
            "steps": probe.steps_used + move.steps_used,
        }
        round_logs.append(visited)
        # 每轮把探针幅度减半：越接近零点，大探针越容易把误差放大成噪声。
        probe_deg = 3.0
        if move.terminated:
            break
    log["rounds"] = round_logs


POLICIES = {
    "ECMReach": expert_ecm_reach,
    "MisOrient": expert_misorient,
}


def run_cell(task: str, seed: int) -> dict[str, Any]:
    """跑一个 (task, seed) 单元，返回可序列化的结果。"""

    backend = EcmBackend(task, seed=seed)
    try:
        robo = EcmRobot(backend)
        started = time.perf_counter()
        log: dict[str, Any] = {"start_step": robo.state().step}
        try:
            POLICIES[task](robo, log)
        except EpisodeFinished as exc:  # 成功即终止，是 PyRUA-Lean 的正常语义
            log["finished"] = exc.reason

        final = robo.state()
        log.update(
            {
                "task": task,
                "seed": seed,
                "success": final.success,
                "step": final.step,
                "steps_left": final.steps_left,
                "goal_dist": round(final.goal_dist, 5),
                "elapsed_s": round(time.perf_counter() - started, 2),
            }
        )
        return log
    finally:
        backend.close()


def _parse_seeds(text: str) -> list[int]:
    if "-" in text:
        lo, hi = text.split("-", 1)
        return list(range(int(lo), int(hi) + 1))
    return [int(part) for part in text.split(",") if part.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", action="append", choices=TASKS, help="可重复；默认全部")
    parser.add_argument("--seeds", default="0-9", help="如 0-9 或 0,3,7")
    parser.add_argument("--json", action="store_true", help="只输出 JSON")
    parser.add_argument("--verbose", action="store_true", help="打印每个阶段")
    args = parser.parse_args(argv)

    tasks = tuple(args.task) if args.task else TASKS
    seeds = _parse_seeds(args.seeds)
    rows: list[dict[str, Any]] = []
    started = time.perf_counter()
    for task in tasks:
        for seed in seeds:
            row = run_cell(task, seed)
            rows.append(row)
            if not args.json:
                print(
                    f"{task:12s} seed={seed:<3d} success={str(row['success']):5s} "
                    f"steps={row['step']:<3d} goal_dist={row['goal_dist']:.4f}"
                )
                if args.verbose:
                    for key in ("start", "move", "rounds", "finished"):
                        if key in row:
                            print(f"    {key}: {row[key]}")

    if not args.json:
        print()
        for task in tasks:
            group = [r for r in rows if r["task"] == task]
            hits = sum(bool(r["success"]) for r in group)
            steps = [r["step"] for r in group]
            print(
                f"{task:12s} {hits}/{len(group)}  "
                f"steps min/med/max={min(steps)}/{sorted(steps)[len(steps) // 2]}/{max(steps)}"
            )
        print(f"total {time.perf_counter() - started:.1f}s")
    else:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0 if all(r["success"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())