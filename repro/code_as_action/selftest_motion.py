"""运动层自检：不调用任何 LLM，验证 ``robo`` 原语是否真的能完成任务。

跑三件事：
1. 打印 step 0 的 State，确认坐标系/量纲；
2. 用 ``move_to`` + ``set_gripper`` 写一个"手工策略"跑 NeedlePick，
   逐步打印每步的 ``reached`` / ``final_dist`` / ``grasp_constraint``；
3. ``--oracle`` 时再用官方脚本策略跑同一个 seed，作为环境完整性对照。

用法::

    python -m repro.code_as_action.selftest_motion --task NeedlePick --seed 0
    python -m repro.code_as_action.selftest_motion --task NeedlePick --oracle
"""

from __future__ import annotations

import argparse
import json
import sys

import repro.code_as_action  # noqa: F401  # 装好 sys.path
from pyrualean._backend import EpisodeFinished
from repro.code_as_action.surrol_adapter import SurrolBackend, SurrolRobot


def _fmt(value, nd: int = 4) -> str:
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(f"{float(v):.{nd}f}" for v in value) + "]"
    if isinstance(value, float):
        return f"{value:.{nd}f}"
    return str(value)


def hand_policy(task: str, seed: int) -> dict:
    """不用 LLM 的对照策略：对朝向 → 接近 → 下探 → 抓 → 抬升 → 送到目标。"""
    backend = SurrolBackend(task, seed=seed)
    robo = SurrolRobot(backend)
    report: dict = {"task": task, "seed": seed, "trace": []}
    try:
        s0 = robo.state()
        report["state0"] = {
            "tip_pos": _fmt(s0.tip_pos),
            "tip_euler": _fmt(s0.tip_euler),
            "achieved_goal": _fmt(s0.achieved_goal),
            "desired_goal": _fmt(s0.desired_goal),
            "object_pos": _fmt(s0.object_pos),
            "object_yaw": s0.object_yaw,
            "goal_dist": s0.goal_dist,
            "world_scale": s0.world_scale,
            "steps_left": s0.steps_left,
            "jaw_opening": s0.jaw_opening,
        }
        unit = 0.01 * s0.world_scale  # 单步最大位移
        gx, gy, gz = s0.achieved_goal
        yaw = s0.object_yaw
        clearance = 2.5 * unit

        def record(tag: str, result) -> None:
            row = {"stage": tag, "type": type(result).__name__}
            for field in ("reached", "final_dist", "steps_used", "grasp_constraint",
                          "jaw_opening_final"):
                if hasattr(result, field):
                    row[field] = getattr(result, field)
            row["goal_dist"] = robo.state().goal_dist
            report["trace"].append(row)

        try:
            record("pre-approach", robo.move_to(
                [gx, gy, gz + clearance], gripper=1.0, target_yaw=yaw, max_steps=20))
            record("descend", robo.move_to(
                [gx, gy, gz], gripper=1.0, step_clip=0.3 * unit, max_steps=25))
            record("grasp", robo.set_gripper(True, steps=5))
            record("lift", robo.move_to(
                [gx, gy, gz + 0.8 * clearance], gripper=-1.0, max_steps=15))
            record("to-goal", robo.move_to(
                list(robo.state().desired_goal), gripper=-1.0, max_steps=25))
            record("to-goal-fine", robo.move_to(
                list(robo.state().desired_goal), gripper=-1.0,
                step_clip=0.2 * unit, max_steps=12))
        except EpisodeFinished as exc:
            # 成功即终止：这是 PyRUA-Lean 的正常结束方式，不是错误
            report["trace"].append({"stage": "episode-finished", "type": "EpisodeFinished",
                                    "reason": exc.reason})

        final = robo.state()
        report.update(
            {
                "success": bool(final.success),
                "terminated": bool(final.terminated),
                "truncated": bool(final.truncated),
                "steps_used": final.step,
                "goal_dist": final.goal_dist,
                "jaw_opening": final.jaw_opening,
                "final_tip": _fmt(final.tip_pos),
                "final_achieved": _fmt(final.achieved_goal),
                "ledger": [
                    {"tool": r.tool, "ok": r.ok, "env_steps": r.env_steps,
                     "error": r.error, "summary": r.summary}
                    for r in robo._ledger
                ],
            }
        )
        return report
    finally:
        backend.close()


def oracle_policy(task: str, seed: int, max_steps: int = 50) -> dict:
    """官方脚本策略，作为"环境 + 预算"是否与我之前复现一致的对照。"""
    import numpy as np

    backend = SurrolBackend(task, seed=seed, max_episode_steps=max_steps)
    inner = backend._inner
    try:
        obs = inner._get_obs()
        success = False
        steps = 0
        for steps in range(1, max_steps + 1):
            action = inner.get_oracle_action(obs)
            obs, _r, _d, _t, info = backend._env.step(np.asarray(action))
            if float(info.get("is_success", 0.0)) > 0.5:
                success = True
                break
        return {"task": task, "seed": seed, "oracle_success": success, "steps": steps}
    finally:
        backend.close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--task", default="NeedlePick")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--oracle", action="store_true", help="同时跑官方 oracle 对照")
    ap.add_argument("--json", action="store_true", help="只输出 JSON")
    args = ap.parse_args(argv)

    out: dict = {}
    if args.oracle:
        out["oracle"] = oracle_policy(args.task, args.seed)
    out["hand"] = hand_policy(args.task, args.seed)

    if args.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    if "oracle" in out:
        o = out["oracle"]
        print(f"[oracle] success={o['oracle_success']} steps={o['steps']}")
    h = out["hand"]
    print(f"[state0] {h['state0']}")
    for row in h["trace"]:
        print(f"  {row['stage']:<14} {row.get('type'):<8} "
              f"reached={row.get('reached')} dist={_fmt(row.get('final_dist'))} "
              f"steps={row.get('steps_used')} goal_dist={_fmt(row.get('goal_dist'))} "
              f"grasp={row.get('grasp_constraint')} jaw={row.get('jaw_opening_final')}")
    print(f"[result] success={h['success']} steps_used={h['steps_used']} "
          f"goal_dist={_fmt(h['goal_dist'])} truncated={h['truncated']} "
          f"tip={h['final_tip']} achieved={h['final_achieved']}")
    return 0 if h["success"] else 1


if __name__ == "__main__":
    sys.exit(main())