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

from .surrol_ecm_adapter import PX_PER_NDC

TASKS = ("NeedleReach", "NeedlePick", "GauzeRetrieve")
#: 不是 ``GoalEnv`` 的任务：``_get_obs`` 返回扁平数组，没有 ``achieved_goal`` 键，
#: 也**没有** ``is_success``（ActiveTrack 的 ``info['is_success']`` 恒为 0.0）。
#: 它们要按各自的指标单独统计。
NON_GOALENV = ("ActiveTrack",)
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


def _run_active_track(env, base) -> dict[str, Any]:
    """ActiveTrack 的正确口径：它没有 "success" 这个事件。

    目标方块由 ``_step_callback`` 每步沿轨迹推进 10 个物理步，episode 的结束
    条件是**质心跑出视野**（``done=True``）或走满 500 步。所以这里统计的是
    "跟了多久、跟得多准"：

    * ``steps``：活到第几步；
    * ``survived``：有没有走满全程（没被 done 提前截断）；
    * ``mean_px``：全程平均**真像素**误差（``|centroid| * 128``）。注意官方
      ``homo_delta`` 与它自己打印的 "Pixel error" 用的是 ``* 256``，即半像素
      单位，和这里的数差 2 倍；全仓库统一用真像素。
      **这是质量指标，不是成败判据**：实测官方 oracle 在这
      10 次里平均 8.4–19.7 px，没有一次低于 8 px，却一次都没跟丢；
    * ``mean_reward``：官方稠密奖励的均值。

    所以 ``success`` 取 ``survived`` —— 任务的终止条件本来就是「目标跑出视野」，
    把「跟得多准」当成功标准会把一个满分基线判成 0/10。
    """

    max_steps = MAX_STEPS["ActiveTrack"]
    px, rewards = [], []
    survived = True
    steps = 0
    for _ in range(max_steps):
        raw = base._env._get_obs()
        action = np.asarray(base._env.get_oracle_action(raw), dtype=np.float32)
        _obs, reward, terminated, truncated, _info = env.step(np.clip(action, -1.0, 1.0))
        steps += 1
        px.append(float(np.linalg.norm(np.asarray(raw[-3:-1]))) * PX_PER_NDC)
        rewards.append(float(reward))
        if terminated or truncated:
            survived = not bool(terminated)
            break
    return {
        "task": "ActiveTrack",
        "seed": None,
        "success": bool(survived),
        "steps": steps,
        "goal_dist": round(float(np.mean(px)), 2),
        "survived": survived,
        "mean_px": round(float(np.mean(px)), 2),
        "max_px": round(float(np.max(px)), 2),
        "mean_reward": round(float(np.mean(rewards)), 4),
    }


def run_cell(task: str, seed: int) -> dict[str, Any]:
    """跑一个 (task, seed) 单元，返回 oracle 的结果。"""

    env = make_surrol_env(task, max_episode_steps=MAX_STEPS[task])
    base = env.unwrapped
    try:
        env.reset(seed=seed)
        if task in NON_GOALENV:
            row = _run_active_track(env, base)
            row["seed"] = seed
            return row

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
        achieved = np.asarray(final["achieved_goal"], dtype=np.float64)
        desired = np.asarray(final["desired_goal"], dtype=np.float64)
        if task.endswith("Track"):
            # StaticTrack 的 desired_goal 是 [0,0,0]，而 achieved 的第三位是
            # ``ecm.wz``（工作区下限 0.05）。直接取模会把 0.05 算进去，得到一个
            # 和成功完全对不上的数 —— 成功判据只用前两维（见 ``_is_success``）。
            goal_dist = float(np.linalg.norm(achieved[:2] - desired[:2]))
        else:
            goal_dist = float(np.linalg.norm(achieved - desired))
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
                if "mean_px" in row:
                    print(
                        f"{task:15s} seed={seed:<3d} oracle_success={str(row['success']):5s} "
                        f"steps={row['steps']:<3d} mean_px={row['mean_px']:<7.2f} "
                        f"max_px={row['max_px']:<7.2f} reward={row['mean_reward']:.3f} "
                        f"survived={row['survived']}"
                    )
                else:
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