"""手工专家策略：验证运动层原语足以完成四类 PSM 任务。

这份脚本是 Stage 1 的"地面真值"：它不调用任何 LLM，只是把人类对任务的
理解写成一段顺序代码，用来回答一个问题——

    给定 ``move_to`` / ``set_gripper`` / ``state`` 三个原语，
    一个称职的程序员（或模型）能不能在 50 步预算内完成任务？

如果这个脚本都跑不动，那么 LLM 一定跑不动，问题在原语层而不是模型层。
如果它跑得动而 LLM 跑不动，问题才在"把任务翻译成程序"这一环。

用法::

    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_policy
    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_policy --task NeedlePick --seeds 0-9
"""

from __future__ import annotations

import argparse
import json
import time
from typing import Any

from pyrualean._backend import EpisodeFinished

from .surrol_adapter import SurrolBackend, SurrolRobot

#: 全部四个"单臂 PSM + 5 维动作"任务。
#:
#: ``PegTransfer`` 曾经是 0/6：不是预算问题，而是松手点算错了 —— 它的 goal
#: 是目标**销钉**坐标，而成功判据看的是工件 link1，两者差一个恒定的
#: ``link1 - base`` 偏移（模长 0.025，正好等于容差）。适配层把这个偏移
#: 算进 ``state().place_point``。另外工件要**落**到销钉上，下放会把它顶掉，
#: 所以在搬运高度松手。修正后 10/10（34–47 步）。
TASKS = ("NeedleReach", "NeedlePick", "GauzeRetrieve", "PegTransfer")


def expert_policy(robo: SurrolRobot) -> dict[str, Any]:
    """把"对齐 → 悬停 → 下探 → 闭爪 → 抬升 → 送到目标"写死成程序。

    里面每一个常数都来自官方 ``_sample_goal_callback`` 的 waypoint 结构，
    并被 ``selftest_policy`` 的扫描验证过；``world_scale`` 让代码与 SurRoL
    的 ``SCALING`` 无关。
    """

    s0 = robo.state()
    unit = 0.01 * s0.world_scale  # 单位动作对应的世界位移（NeedlePick: 0.05）
    log: dict[str, Any] = {"start_step": s0.step, "grasp": None, "holds": None}

    try:
        if s0.grasp_point is not None:
            gx, gy, gz = s0.grasp_point
            # 工件偏航角的参考值；reach 任务没有工件，走下面的 else 分支。
            oyaw = s0.object_yaw if s0.object_yaw is not None else 0.0
            # 1) 悬停到抓取点正上方 2.5 unit（= 2.5 cm），同时把工具
            #    偏航角转到工件的偏航角。两步并行，对齐不额外花步数：
            #    满幅 yaw 一步 0.52 rad，临界增益下误差每步减半。
            #    针是细长件，必须让夹爪跨在针轴上；横着夹会夹空或把针顶飞。
            robo.move_to(
                [gx, gy, gz + 2.5 * unit],
                gripper=1.0,
                target_yaw=oyaw,
                step_clip=0.8 * unit,
                max_steps=14,
            )
            # 2) 慢速下探到抓取点本身。``grasp_point`` 已经把"官方 waypoint 在
            #    EEF 坐标系、而 move_to 伺服 tip 坐标系"这件事算好了，不要再
            #    自己减一个偏移：多下探 2 mm 就会把工件顶开、夹爪夹空。
            robo.move_to(
                [gx, gy, gz],
                gripper=1.0,
                target_yaw=oyaw,
                step_clip=0.3 * unit,
                max_steps=20,
            )
            # 3) 闭爪。SurRoL 没有 hold 动作，4 步足够闭合并让物理稳定。
            grip = robo.set_gripper(True, steps=4)
            log["grasp"] = {
                "jaw_opening_final": grip.jaw_opening_final,
                "jaws_blocked": grip.jaws_blocked,
            }
            # 4) 原地抬升 3.5 unit。这一步必须显式传 gripper=-1.0，否则夹爪
            #    张开把工件丢掉；抬升后 SurRoL 才创建刚性约束（两阶段抓取第二步）。
            high = gz + 3.5 * unit
            robo.move_to([gx, gy, high], gripper=-1.0, max_steps=12)
            log["holds"] = robo.state().holding
            # 5) 先在高处平移到目标正上方，再垂直下放。斜着直插会把工件怼进
            #    器械/托盘，官方 oracle 也是"高抬 → 平移 → 下放"的三段式。
            st = robo.state()
            dx, dy, dz_goal = st.place_point or st.desired_goal
            # place_point 与 desired_goal 不同 ⇒ goal 是夹具（销钉），工件要
            # 落上去：在高处松手让它自己落。下放会撞销钉把工件顶掉（0/10）。
            settle = (
                abs(dx - st.desired_goal[0]) > 1e-4
                or abs(dy - st.desired_goal[1]) > 1e-4
            )
            robo.move_to([dx, dy, high], gripper=-1.0, step_clip=0.8 * unit, max_steps=20)
            if not settle:
                robo.move_to([dx, dy, dz_goal], gripper=-1.0, step_clip=0.4 * unit, max_steps=20)
            log["deliver"] = {"goal_dist": round(robo.state().goal_dist, 5)}
            # 6) 松开。成功谓词看的是工件而不是工具，松手后工件留在目标处才稳。
            robo.set_gripper(False, steps=6 if settle else 4)
        else:
            # 无物件的 reach 任务：直接把 tip 送到目标。
            robo.move_to(
                list(robo.state().desired_goal),
                gripper=1.0,
                step_clip=0.8 * unit,
                max_steps=20,
            )
    except EpisodeFinished as exc:  # 成功即终止，是 PyRUA-Lean 的正常语义
        log["finished"] = exc.reason

    final = robo.state()
    log.update(
        {
            "success": final.success,
            "step": final.step,
            "goal_dist": round(final.goal_dist, 5),
            "holding": final.holding,
        }
    )
    return log


def run_cell(task: str, seed: int) -> dict[str, Any]:
    """跑一个 (task, seed) 单元，返回可序列化的结果。"""

    backend = SurrolBackend(task, seed=seed)
    try:
        robo = SurrolRobot(backend)
        started = time.perf_counter()
        log = expert_policy(robo)
        log["elapsed_s"] = round(time.perf_counter() - started, 2)
        log["task"] = task
        log["seed"] = seed
        log["max_steps"] = backend._max_steps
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
    parser.add_argument("--seeds", default="0-5", help="如 0-9 或 0,3,7")
    parser.add_argument("--json", action="store_true", help="只输出 JSON")
    args = parser.parse_args(argv)

    tasks = tuple(args.task) if args.task else TASKS
    seeds = _parse_seeds(args.seeds)
    rows = []
    started = time.perf_counter()
    for task in tasks:
        for seed in seeds:
            row = run_cell(task, seed)
            rows.append(row)
            if not args.json:
                print(
                    f"{task:15s} seed={seed:<3d} success={str(row['success']):5s} "
                    f"steps={row['step']:<3d} goal_dist={row['goal_dist']:.4f} "
                    f"holding={row['holding']} grasp={row.get('grasp')}"
                )

    summary = {task: [r for r in rows if r["task"] == task] for task in tasks}
    if not args.json:
        print()
        for task, group in summary.items():
            hits = sum(bool(r["success"]) for r in group)
            steps = [r["step"] for r in group]
            print(
                f"{task:15s} {hits}/{len(group)}  "
                f"steps min/med/max={min(steps)}/{sorted(steps)[len(steps) // 2]}/{max(steps)}"
            )
        print(f"total {time.perf_counter() - started:.1f}s")
    else:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0 if all(r["success"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())