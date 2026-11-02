"""双臂任务的探针：打印初始位姿、目标、以及两个旋转通道的实测增益。

跑法::

    envs/surrol-py311/bin/python -m repro.code_as_action.bimanual_probe --task BiPegTransfer

只用于开发期标定，不进入 LLM 的接口面。测增益时保持夹爪状态不变
（把实测的 jaw 状态镜像回动作），否则一开夹爪就把针掉了。
"""

from __future__ import annotations

import argparse

import numpy as np
import pybullet as p

from surrol.utils.pybullet_utils import get_link_pose
from surrol.utils.robotics import get_euler_from_matrix

from repro.surrol_compat import MAX_STEPS, make_surrol_env


def _pose(psm) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    tip = np.asarray(get_link_pose(psm.body, psm.TIP_LINK_INDEX)[0], dtype=float)
    eef = np.asarray(get_link_pose(psm.body, psm.EEF_LINK_INDEX)[0], dtype=float)
    pose_world = psm.pose_rcm2world(psm.get_current_position())
    eul = np.asarray(get_euler_from_matrix(np.asarray(pose_world)[:3, :3]), dtype=float)
    return tip, eef, eul


def _grip(psm) -> float:
    return -1.0 if psm.get_current_jaw_position() < 0.5 * np.deg2rad(40.0) else 1.0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", default="BiPegTransfer")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--gain", type=float, default=0.4)
    args = parser.parse_args(argv)

    env = make_surrol_env(args.task, max_episode_steps=MAX_STEPS[args.task])
    base = env.unwrapped
    inner = base._env
    try:
        env.reset(seed=args.seed)
        print(f"task={args.task} ACTION_SIZE={inner.ACTION_SIZE} MODE={inner.ACTION_MODE} "
              f"SCALING={inner.SCALING} block_gripper={inner.block_gripper} "
              f"has_object={inner.has_object} waypoint_goal={inner._waypoint_goal}")
        obs = inner._get_obs()
        print("achieved_goal", np.round(obs["achieved_goal"], 4))
        print("desired_goal ", np.round(obs["desired_goal"], 4))
        for i, psm in enumerate((inner.psm1, inner.psm2)):
            tip, eef, eul = _pose(psm)
            print(f"psm{i+1} tip={np.round(tip, 4)} eef={np.round(eef, 4)} "
                  f"eul(deg)={np.round(np.rad2deg(eul), 2)} jaw={psm.get_current_jaw_position():.4f}")
        print(f"activated={inner._activated} constraint={inner._contact_constraint}")
        if inner.has_object:
            print("obj base", np.round(get_link_pose(inner.obj_id, -1)[0], 4),
                  "link1", np.round(get_link_pose(inner.obj_id, inner.obj_link1)[0], 4),
                  "link2", np.round(get_link_pose(inner.obj_id, inner.obj_link2)[0], 4))

        for arm in (0, 1):
            psm = (inner.psm1, inner.psm2)[arm]
            _, _, before = _pose(psm)
            action = np.zeros(inner.ACTION_SIZE)
            action[0 * 5 + 4] = _grip(inner.psm1)
            action[1 * 5 + 4] = _grip(inner.psm2)
            action[arm * 5 + 3] = args.gain
            env.step(action)
            _, _, after = _pose(psm)
            d = np.rad2deg(after - before)
            print(f"arm{arm} rot channel +{args.gain} -> delta eul(deg)={np.round(d, 3)}")
        return 0
    finally:
        env.close()


if __name__ == "__main__":
    raise SystemExit(main())