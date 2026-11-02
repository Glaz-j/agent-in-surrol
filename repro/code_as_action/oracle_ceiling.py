"""官方 oracle 的成功率上限：Stage 1 一切数字的对照基线。

为什么要单独跑这个：SurRoL 的 ``NeedlePick`` 源码里作者自己留了一行
``# TODO: grasp is sometimes not stable; check how to fix this``。也就是说，
"针抓不稳"是任务自带的接触噪声，而不是我们的运动层缺陷。任何"专家策略
n/10"或"LLM n/10"都必须和**同一批 seed 上官方 oracle 的 n/10**比较，
否则会把任务的接触噪声误记成方法的能力差异。

本脚本只跑 ``get_oracle_action()``，不涉及 ``robo`` 接口。

用法::

    envs/surrol-py311/bin/python -m repro.code_as_action.oracle_ceiling --seeds 0-9
"""

from __future__ import annotations

import argparse
import json
import time
from typing import Any

import numpy as np

from repro.surrol_compat import MAX_STEPS, make_surrol_env

TASKS = ("NeedleReach", "NeedlePick", "GauzeRetrieve")
#: 可用 --task 额外指定的任务（默认不跑，避免改变 Stage 1 的 30 cell 口径）。
EXTRA_TASKS = (
    "PegTransfer",
    "NeedleRegrasp",
    "BiPegTransfer",
    "ECMReach",
    "MisOrient",
    "StaticTrack",
    "ActiveTrack",
)


def run_cell(task: str, seed: int) -> dict[str, Any]:
    """跑一个 (task, seed) 单元，返回 oracle 的结果。"""

    env = make_surrol_env(task, max_episode_steps=MAX_STEPS[task])
    base = env.unwrapped
    try:
        env.reset(seed=seed)
        success, steps = False, 0
        for _ in range(MAX_STEPS[task]):
            raw = base._env._get_obs()
            action = np.asarray(base._env.get_oracle_action(raw), dtype=np.float32)
            _obs, _reward, terminated, truncated, info = env.step(np.clip(action, -1.0, 1.0))
            steps += 1
            if info.get("is_success", 0.0) or terminated:
                success = bool(info.get("is_success", 0.0))
                break
            if truncated:
                break
        # 距离直接从最终观测算；官方 env 本身没有 goal_dist 属性
        final = base._env._get_obs()
        goal_dist = float(
            np.linalg.norm(np.asarray(final["achieved_goal"]) - np.asarray(final["desired_goal"]))
        )
        return {
            "task": task,
            "seed": seed,
            "success": success,
            "steps": steps,
            "goal_dist": round(goal_dist, 5),
        }
    finally:
        env.close()


def _parse_seeds(text: str) -> list[int]:
    if "-" in text:
        lo, hi = text.split("-", 1)
        return list(range(int(lo), int(hi) + 1))
    return [int(part) for part in text.split(",") if part.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", action="append", choices=TASKS + EXTRA_TASKS,
                        help="可重复；默认跑 TASKS 三个")
    parser.add_argument("--seeds", default="0-9")
    parser.add_argument("--json", action="store_true")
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
                    f"{task:15s} seed={seed:<3d} oracle_success={str(row['success']):5s} "
                    f"steps={row['steps']:<3d} goal_dist={row['goal_dist']:.4f}"
                )

    if not args.json:
        print()
        for task in tasks:
            group = [r for r in rows if r["task"] == task]
            hits = sum(bool(r["success"]) for r in group)
            print(f"{task:15s} oracle {hits}/{len(group)}")
        print(f"total {time.perf_counter() - started:.1f}s")
    else:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0 if all(r["success"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())