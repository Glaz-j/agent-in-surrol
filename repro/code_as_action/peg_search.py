"""PegTransfer 路线搜索。

诊断链：

1. ``diagnose_peg``：抓取/抬升/搬运都成功，失败在最后一段（撞销钉 + 预算耗尽）。
2. ``trace_oracle_peg``：官方 oracle 的松手点不是 ``desired_goal``，而是
   ``goal + (link1 - base)``，即目标销钉坐标加上工件自身的抓取点偏移。
   因为 ``achieved_goal`` 判的是 link1，而 ``goal`` 是销钉（底座）坐标系。

本脚本对比是否加该偏移、以及松手高度。

用法::

    envs/surrol-py311/bin/python -m repro.code_as_action.peg_search --seeds 0-9
"""

from __future__ import annotations

import argparse
import json
from typing import Any

from pyrualean._backend import EpisodeFinished

from .surrol_adapter import SurrolBackend, SurrolRobot


def _parse_seeds(text: str) -> list[int]:
    if "-" in text:
        lo, hi = text.split("-", 1)
        return list(range(int(lo), int(hi) + 1))
    return [int(p) for p in text.split(",") if p.strip()]


def run_policy(robo: SurrolRobot, *, hover_u: float, release_u: float,
               close_steps: int, aim_offset: bool) -> dict[str, Any]:
    """release_u > 0 表示在 grasp 点上方该 unit 处松手；0 表示下放到 goal_z。"""
    log: dict[str, Any] = {}
    try:
        s0 = robo.state()
        u = 0.01 * s0.world_scale
        g = list(s0.grasp_point)
        yaw = s0.object_yaw if s0.object_yaw is not None else 0.0

        robo.move_to([g[0], g[1], g[2] + hover_u * u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u, max_steps=14)
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=yaw, step_clip=0.3 * u, max_steps=20)
        robo.set_gripper(True, steps=close_steps)
        high = g[2] + 3.5 * u
        robo.move_to([g[0], g[1], high], gripper=-1.0, max_steps=12)
        log["holds_after_lift"] = robo.state().holding

        st = robo.state()
        dx, dy, dz = st.desired_goal
        if aim_offset and st.object_pos is not None:
            # link1 相对底座（= 销钉坐标系）的偏移
            dx += g[0] - st.object_pos[0]
            dy += g[1] - st.object_pos[1]
        log["aim"] = [round(dx, 4), round(dy, 4)]

        robo.move_to([dx, dy, high], gripper=-1.0, step_clip=0.8 * u, max_steps=20)
        if release_u > 0:
            robo.move_to([dx, dy, g[2] + release_u * u], gripper=-1.0,
                         step_clip=0.5 * u, max_steps=20)
        else:
            robo.move_to([dx, dy, dz], gripper=-1.0, step_clip=0.4 * u, max_steps=20)
        robo.set_gripper(False, steps=6)
    except EpisodeFinished as exc:
        log["finished"] = exc.reason

    final = robo.state()
    log.update(success=final.success, steps=final.step, goal_dist=final.goal_dist)
    return log


MODES = {
    # 名字: (hover_u, release_u, close_steps, aim_offset)
    "A_current":        (2.5, 0.0, 4, False),
    "B_offset_descend": (2.5, 0.0, 4, True),
    "C_offset_high":    (2.5, 3.5, 4, True),
    "D_offset_high4":   (2.5, 4.0, 4, True),
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", default="0-9")
    ap.add_argument("--modes", nargs="+", default=list(MODES), choices=list(MODES))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    seeds = _parse_seeds(args.seeds)

    table: dict[str, list[dict[str, Any]]] = {}
    for mode in args.modes:
        hover_u, release_u, close_steps, aim_offset = MODES[mode]
        rows = []
        for seed in seeds:
            backend = SurrolBackend("PegTransfer", seed=seed)
            try:
                row = run_policy(SurrolRobot(backend), hover_u=hover_u,
                                 release_u=release_u, close_steps=close_steps,
                                 aim_offset=aim_offset)
            finally:
                backend.close()
            row["seed"] = seed
            rows.append(row)
            if not args.json:
                print(f"{mode:18s} seed={seed:<3d} success={str(row['success']):5s} "
                      f"steps={row['steps']:<3d} gd={row['goal_dist']:.4f} "
                      f"aim={row.get('aim')} lift_hold={row.get('holds_after_lift')}")
        table[mode] = rows

    print()
    for mode, rows in table.items():
        hits = sum(bool(r["success"]) for r in rows)
        steps = [r["steps"] for r in rows]
        print(f"{mode:18s} {hits}/{len(rows)}  steps min/med/max="
              f"{min(steps)}/{sorted(steps)[len(steps)//2]}/{max(steps)}")

    if args.json:
        print(json.dumps(table, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())