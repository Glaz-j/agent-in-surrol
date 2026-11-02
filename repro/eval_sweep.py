"""对一系列 checkpoint 逐一评估，得到"成功率-训练步数"曲线。

用法：
    PYTHONPATH=. envs/surrol-py311/bin/python repro/eval_sweep.py \
        --task ECMReach --glob "results/rl/checkpoints/ECMReach/step_*.zip" --episodes 50
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re

from repro.surrol_compat import make_surrol_env
from repro.train_sac_her import evaluate


def step_of(path: str) -> int:
    m = re.search(r"step_(\d+)", os.path.basename(path))
    return int(m.group(1)) if m else -1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--glob", required=True)
    ap.add_argument("--episodes", type=int, default=50)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    from stable_baselines3 import SAC
    from stable_baselines3.common.vec_env import DummyVecEnv, VecMonitor

    paths = sorted(glob.glob(args.glob), key=step_of)
    if not paths:
        raise SystemExit(f"没有匹配到文件: {args.glob}")

    curve = []
    for path in paths:
        # HerReplayBuffer 在 _setup_model 里断言 env 非空，因此加载时必须传环境；
        # 加载完立即关闭，避免同进程内同时存在两个 pybullet client（SurRoL 使用默认 cid=0）。
        load_env = VecMonitor(
            DummyVecEnv([lambda: make_surrol_env(args.task)]),
            info_keywords=("is_success",),
        )
        model = SAC.load(path, env=load_env, device="cpu")
        load_env.close()
        res = evaluate(model, args.task, args.episodes, seed=30000)
        res["steps"] = step_of(path)
        res["ckpt"] = path
        curve.append(res)
        print(
            f"[sweep] {args.task} step={res['steps']:>6}  "
            f"success={res['success_rate']:.3f}  return={res['mean_return']:.2f}",
            flush=True,
        )

    out = args.out or f"results/rl/sweep_{args.task}.json"
    with open(out, "w") as f:
        json.dump({"task": args.task, "episodes": args.episodes, "curve": curve}, f, indent=2)
    print(f"[sweep] -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())