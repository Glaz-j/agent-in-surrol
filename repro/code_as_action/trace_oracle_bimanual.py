"""打印双臂任务官方 oracle 的 waypoint 与逐步位姿，用来读懂任务机制。

跑法::

    envs/surrol-py311/bin/python -m repro.code_as_action.trace_oracle_bimanual --task BiPegTransfer
"""

from __future__ import annotations

import argparse

import numpy as np

from repro.surrol_compat import MAX_STEPS, make_surrol_env


def _fmt(v) -> str:
    return "(" + ", ".join(f"{x:+.3f}" for x in np.asarray(v, dtype=float).ravel()) + ")"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", default="BiPegTransfer")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    env = make_surrol_env(args.task, max_episode_steps=MAX_STEPS[args.task])
    base = env.unwrapped
    inner = base._env
    try:
        env.reset(seed=args.seed)
        print(f"=== {args.task} seed={args.seed} SCALING={inner.SCALING} "
              f"MODE={inner.ACTION_MODE} block_gripper={inner.block_gripper}")
        print("goal      ", _fmt(inner.goal))
        if hasattr(inner, "_pegs"):
            print("_pegs     ", inner._pegs)
        print("obj_id    ", inner.obj_id, "obj_link1", inner.obj_link1, inner.obj_link2)
        if hasattr(inner, "_blocks"):
            print("_blocks   ", inner._blocks)
        for i, wp in enumerate(inner._waypoints or []):
            if wp is None:
                continue
            print(f"wp{i:<2d} arm0 pos={_fmt(wp[0:3])} yaw={np.rad2deg(wp[3]):+6.1f} grip={wp[4]:+.1f}"
                  f" | arm1 pos={_fmt(wp[5:8])} yaw={np.rad2deg(wp[8]):+6.1f} grip={wp[9]:+.1f}")
        print()
        for step in range(MAX_STEPS[args.task]):
            obs = inner._get_obs()
            action = np.asarray(inner.get_oracle_action(obs), dtype=np.float32)
            _o, _r, term, trunc, info = env.step(np.clip(action, -1.0, 1.0))
            ob = obs["observation"]
            done = [i for i, wp in enumerate(inner._waypoints or []) if wp is None]
            print(f"step{step + 1:<3d} eef0={_fmt(ob[0:3])} eef1={_fmt(ob[7:10])} "
                  f"jaw=({ob[6]:+.2f},{ob[13]:+.2f}) obj={_fmt(obs['achieved_goal'])} "
                  f"gd={np.linalg.norm(np.asarray(obs['achieved_goal']) - np.asarray(inner.goal)):.4f} "
                  f"act={int(inner._activated)} done={len(done)} ok={float(info.get('is_success', 0.0)):.0f}")
            if term or trunc:
                break
        return 0
    finally:
        env.close()


if __name__ == "__main__":
    raise SystemExit(main())