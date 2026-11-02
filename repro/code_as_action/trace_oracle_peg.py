"""逐帧打印官方 oracle 在 PegTransfer 上的轨迹，用于对照。"""

from __future__ import annotations

import argparse

import numpy as np

from repro.surrol_compat import MAX_STEPS, make_surrol_env


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    env = make_surrol_env("PegTransfer", max_episode_steps=MAX_STEPS["PegTransfer"])
    base = env.unwrapped
    try:
        env.reset(seed=args.seed)
        inner = base._env
        print(f"goal={np.round(inner.goal, 4)}  waypoints:")
        for i, w in enumerate(inner._waypoints):
            print(f"  [{i}] {np.round(np.asarray(w), 4) if w is not None else None}")

        for step in range(MAX_STEPS["PegTransfer"]):
            raw = inner._get_obs()
            action = np.clip(np.asarray(inner.get_oracle_action(raw), dtype=np.float32), -1, 1)
            obs, _r, terminated, truncated, info = env.step(action)
            o = inner._get_obs()
            eef = np.round(o["observation"][:3], 4)
            jaw = float(inner.psm1.get_current_jaw_position())
            print(f"step {step + 1:>2}  eef={eef}  act={np.round(action, 3)}  jaw={jaw:.3f}  "
                  f"gd={np.linalg.norm(o['achieved_goal'] - o['desired_goal']):.4f}  "
                  f"wp_left={sum(w is not None for w in inner._waypoints)}  succ={info.get('is_success')}")
            if info.get("is_success") or terminated or truncated:
                break
    finally:
        env.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())