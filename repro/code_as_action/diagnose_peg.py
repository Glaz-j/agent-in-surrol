"""PegTransfer 诊断：逐阶段观察夹爪、工件高度与接触约束。

问题：手动专家策略在 PegTransfer 上 0/6（50–100 步预算），而同样三个原语
在 NeedlePick / GauzeRetrieve 上 30/30。本脚本不猜，只测量：

  hover → descend → close → lift

每个阶段后打印 tip / 工件 z / 夹爪开合 / holding / goal_dist，并直接读
SurRoL 内部的 ``_activated`` 与 ``_contact_constraint``，判断失败点在
"没夹住" 还是 "夹住了但搬运中掉了"。

用法::

    envs/surrol-py311/bin/python -m repro.code_as_action.diagnose_peg --seed 0
"""

from __future__ import annotations

import argparse
import json
from typing import Any

import numpy as np
import pybullet as p
from surrol.utils.pybullet_utils import get_link_pose

from pyrualean._backend import EpisodeFinished

from .surrol_adapter import SurrolBackend, SurrolRobot


def _snap(robo: SurrolRobot, backend: SurrolBackend, label: str) -> dict[str, Any]:
    env = backend._inner
    s = robo.state()
    obj_z = None
    if getattr(env, "has_object", False):
        obj_z = round(float(get_link_pose(env.obj_id, -1)[0][2]), 5)
    return {
        "phase": label,
        "step": s.step,
        "tip": [round(v, 4) for v in s.tip_pos],
        "obj_z": obj_z,
        "holding": s.holding,
        "jaw": s.jaw_opening,
        "activated": int(getattr(env, "_activated", -1)),
        "constraint": getattr(env, "_contact_constraint", None) is not None,
        "goal_dist": s.goal_dist,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    backend = SurrolBackend("PegTransfer", seed=args.seed)
    rows: list[dict[str, Any]] = []
    try:
        robo = SurrolRobot(backend)
        env = backend._inner
        s0 = robo.state()
        u = 0.01 * s0.world_scale

        # 几何：目标销钉、工件 base / link1、抓取点
        goal = np.asarray(s0.desired_goal, dtype=float)
        base_pos, _ = get_link_pose(env.obj_id, -1)
        link_pos, orn1 = get_link_pose(env.obj_id, int(env.obj_link1))
        peg_pos, _ = get_link_pose(env.obj_ids["fixed"][1], int(env._pegs[0]))
        rows.append(
            {
                "phase": "geometry",
                "world_scale": s0.world_scale,
                "max_steps": backend._max_steps,
                "goal": [round(float(v), 5) for v in goal],
                "goal_peg": [round(float(v), 5) for v in peg_pos],
                "obj_base": [round(float(v), 5) for v in base_pos],
                "obj_link1": [round(float(v), 5) for v in link_pos],
                "grasp_point": s0.grasp_point,
                "object_yaw": s0.object_yaw,
                "tip_at_start": s0.tip_pos,
                "tip_minus_eef": round(backend._tip_minus_eef_z(), 5),
                "n_blocks": len(getattr(env, "_blocks", [])),
            }
        )
        rows.append(_snap(robo, backend, "start"))

        g = list(s0.grasp_point)
        yaw = s0.object_yaw if s0.object_yaw is not None else 0.0

        try:
            m = robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                             target_yaw=yaw, step_clip=0.8 * u, max_steps=14)
            rows.append({**_snap(robo, backend, "hover"),
                         "reached": m.reached, "yaw_reached": m.yaw_reached,
                         "dist": round(m.final_dist, 5)})

            m = robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                             target_yaw=yaw, step_clip=0.3 * u, max_steps=20)
            rows.append({**_snap(robo, backend, "descend"),
                         "reached": m.reached, "dist": round(m.final_dist, 5)})

            grip = robo.set_gripper(True, steps=4)
            rows.append({**_snap(robo, backend, "close"),
                         "jaws_blocked": grip.jaws_blocked,
                         "jaw_final": grip.jaw_opening_final})

            m = robo.move_to([g[0], g[1], g[2] + 3.5 * u], gripper=-1.0, max_steps=12)
            rows.append({**_snap(robo, backend, "lift"),
                         "reached": m.reached, "dist": round(m.final_dist, 5)})

            if robo.state().holding:
                high = g[2] + 3.5 * u
                dx, dy, dz = robo.state().desired_goal
                m = robo.move_to([dx, dy, high], gripper=-1.0,
                                 step_clip=0.8 * u, max_steps=20)
                rows.append({**_snap(robo, backend, "translate_high"),
                             "reached": m.reached})
                m = robo.move_to([dx, dy, dz], gripper=-1.0,
                                 step_clip=0.4 * u, max_steps=20)
                rows.append({**_snap(robo, backend, "descend_goal"),
                             "reached": m.reached})
                robo.set_gripper(False, steps=4)
                rows.append(_snap(robo, backend, "release"))
        except EpisodeFinished as exc:
            rows.append({"phase": "episode_finished", "reason": exc.reason})

        rows.append(_snap(robo, backend, "final"))
    finally:
        backend.close()

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for r in rows:
            if r["phase"] == "geometry":
                for k, v in r.items():
                    print(f"  {k:16s} {v}")
                print("-" * 100)
                continue
            print(
                f"{r.get('phase', ''):16s} step={r.get('step', ''):>3} "
                f"tip={r.get('tip')} obj_z={r.get('obj_z')} "
                f"hold={str(r.get('holding')):5s} jaw={r.get('jaw')} "
                f"act={r.get('activated')} cstr={r.get('constraint')} "
                f"gd={r.get('goal_dist')} "
                f"{'reached=' + str(r.get('reached')) if 'reached' in r else ''}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())