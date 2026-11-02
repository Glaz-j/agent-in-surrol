"""图像管线的三个实测底稿：动作增益、可复现性、与官方 oracle 的配对比较。

这个脚本回答 roadmap 第 ④ 阶段的验收问题 —— "能不能用像素误差驱动 cVc"——
并把它拆成三个必须分开看的事实：

``gain``
    一个 ``cvc`` 单位到底让质心走多远。答案是每轴 **0.045 NDC ≈ 5.8 px**，
    而且 pan/tilt 的符号是正的（正动作把质心往 +u / +v 推），dolly 几乎不动
    质心（它沿视线推拉，只改变尺度）。没有这个数，比例控制的增益就没法定。

``repeat``
    ``ActiveTrack`` **不可复现**：``Trajectory(self.workspace_limits, seed=None)``
    在构造时调 ``np.random.seed(None)``，用系统熵重种全局 RNG。同一个 seed
    跑三次，目标方块出现在三个完全不同的位置。所以这个任务的"seed"只是
    名义上的，"n/10" 必须按重复次数统计。

``paired``
    既然不可复现，怎么公平比较两个控制器？把 ``np.random.seed(None)`` 换成一个
    固定值（见 :func:`pinned_rng`），让**官方 oracle 和我们自己的 ``track()``
    跑在同一批轨迹上**，逐条比 ``mean_px``。这是分析手段，不是任务的一部分：
    正式评测仍然用任务自己的随机性。

用法::

    envs/surrol-py311/bin/python -m repro.code_as_action.track_probe --section gain
    envs/surrol-py311/bin/python -m repro.code_as_action.track_probe --section repeat
    envs/surrol-py311/bin/python -m repro.code_as_action.track_probe --section paired --pins 0-3
"""

from __future__ import annotations

import argparse
import contextlib
import time
from typing import Any, Iterator

import numpy as np

from repro.surrol_compat import MAX_STEPS, make_surrol_env

from .surrol_ecm_adapter import PX_PER_NDC, EcmBackend, EcmRobot


@contextlib.contextmanager
def pinned_rng(value: int) -> Iterator[None]:
    """把 ``np.random.seed(None)`` 定向到固定值。

    ``ActiveTrack`` 的 ``Trajectory`` 用 ``seed=None`` 构造，等价于
    ``np.random.seed(None)``，也就是从系统熵重新播种全局 RNG。只在
    ``with`` 块内替换，退出时复原，避免污染同进程里的后续实验。
    """

    original = np.random.seed

    def _seed(seed: Any = None) -> None:
        original(value if seed is None else seed)

    np.random.seed = _seed  # type: ignore[assignment]
    try:
        yield
    finally:
        np.random.seed = original  # type: ignore[assignment]


# -- gain -------------------------------------------------------------------- #


def probe_gain() -> list[dict[str, Any]]:
    """沿三个动作轴各发 0.5 单位，量质心位移，折算成 NDC / 动作单位。"""

    rows: list[dict[str, Any]] = []
    for axis, name in enumerate(("pan", "tilt", "dolly")):
        backend = EcmBackend("StaticTrack", seed=0)
        try:
            robo = EcmRobot(backend)
            action = [0.0, 0.0, 0.0]
            action[axis] = 0.5
            res = robo.cvc(*action, steps=1)
            delta = np.asarray(res.final_ndc, float) - np.asarray(res.start_ndc, float)
            rows.append(
                {
                    "axis": axis,
                    "name": name,
                    "action": 0.5,
                    "start_ndc": [round(float(v), 5) for v in res.start_ndc],
                    "final_ndc": [round(float(v), 5) for v in res.final_ndc],
                    "delta_ndc": [round(float(v), 5) for v in delta],
                    "delta_px": [round(float(v) * PX_PER_NDC, 3) for v in delta],
                    "ndc_per_unit": round(float(np.hypot(*delta)) / 0.5, 5),
                }
            )
        finally:
            backend.close()
    return rows


# -- repeat ------------------------------------------------------------------ #


def probe_repeat(seed: int = 0, repeats: int = 3) -> list[dict[str, Any]]:
    """同一个 seed 连续 reset，看目标质心是不是同一个。"""

    rows: list[dict[str, Any]] = []
    for k in range(repeats):
        backend = EcmBackend("ActiveTrack", seed=seed)
        try:
            robo = EcmRobot(backend)
            view = robo.look()
            rows.append(
                {
                    "repeat": k,
                    "seed": seed,
                    "in_view": view.in_view,
                    "target_ndc": [round(float(v), 4) for v in view.target_ndc],
                    "error_px": round(float(view.error_px), 2),
                }
            )
        finally:
            backend.close()
    return rows


# -- paired ------------------------------------------------------------------ #


def run_oracle(seed: int, steps: int) -> dict[str, Any]:
    """官方 ``get_oracle_action``，逐字照 ``oracle_ceiling._run_active_track``。"""

    env = make_surrol_env("ActiveTrack", max_episode_steps=MAX_STEPS["ActiveTrack"])
    base = env.unwrapped
    px: list[float] = []
    try:
        env.reset(seed=seed)
        steps_used, lost = 0, False
        for _ in range(steps):
            raw = base._env._get_obs()
            action = np.asarray(base._env.get_oracle_action(raw), dtype=np.float32)
            _obs, _reward, terminated, truncated, _info = env.step(np.clip(action, -1.0, 1.0))
            # 真像素：centroid 是 (cX - W/2)/(W/2)，所以 1 单位 = W/2 = 128 px。
            # 官方 ``homo_delta`` 内部用 ``* 256``，是**半像素**单位，别混用。
            px.append(float(np.linalg.norm(np.asarray(raw[-3:-1]))) * PX_PER_NDC)
            steps_used += 1
            if terminated or truncated:
                lost = bool(terminated)
                break
        return {
            "controller": "oracle",
            "start_px": round(px[0], 2),
            "mean_px": round(float(np.mean(px)), 2),
            "worst_px": round(float(np.max(px)), 2),
            "steps": steps_used,
            "lost": lost,
        }
    finally:
        env.close()


def run_expert(seed: int, steps: int) -> dict[str, Any]:
    """适配层的 ``track()``：比例控制 + 可选速度前馈。"""

    backend = EcmBackend("ActiveTrack", seed=seed)
    try:
        robo = EcmRobot(backend)
        tr = robo.track(steps=steps)
        return {
            "controller": "track()",
            "start_px": round(float(tr.start_px), 2),
            "mean_px": round(float(tr.mean_px), 2),
            "worst_px": round(float(tr.worst_px), 2),
            "steps": int(tr.steps_used),
            "lost": bool(tr.lost),
        }
    finally:
        backend.close()


def probe_paired(pins: list[int], steps: int, seed: int = 0) -> list[dict[str, Any]]:
    """同一条（被 pin 住的）轨迹上，oracle 与 track() 各跑一次。"""

    rows: list[dict[str, Any]] = []
    for pin in pins:
        with pinned_rng(pin):
            oracle = run_oracle(seed, steps)
        with pinned_rng(pin):
            expert = run_expert(seed, steps)
        oracle["pin"], expert["pin"] = pin, pin
        # 起始像素误差一致，才说明两条路径拿到的是同一条轨迹。
        oracle["same_track"] = abs(oracle["start_px"] - expert["start_px"]) < 0.5
        rows.append(oracle)
        rows.append(expert)
        print(
            f"pin={pin:<2d} start={oracle['start_px']:7.2f}px "
            f"oracle mean={oracle['mean_px']:6.2f} lost={str(oracle['lost']):5s} | "
            f"track() mean={expert['mean_px']:6.2f} lost={str(expert['lost']):5s} "
            f"same_track={oracle['same_track']}",
            flush=True,
        )
    return rows


# -- main -------------------------------------------------------------------- #


def _parse_ints(text: str) -> list[int]:
    if "-" in text:
        lo, hi = text.split("-", 1)
        return list(range(int(lo), int(hi) + 1))
    return [int(part) for part in text.split(",") if part.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--section", action="append", choices=("gain", "repeat", "paired"), help="可重复；默认全部"
    )
    parser.add_argument("--pins", default="0-3", help="paired 的轨迹编号，如 0-3 或 0,2,5")
    parser.add_argument("--steps", type=int, default=MAX_STEPS["ActiveTrack"])
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args(argv)

    sections = tuple(args.section) if args.section else ("gain", "repeat", "paired")
    started = time.perf_counter()

    if "gain" in sections:
        print("== cvc gain: 0.5 action per axis, StaticTrack seed 0 ==")
        for row in probe_gain():
            print(
                f"  a[{row['axis']}] {row['name']:5s} delta_ndc={row['delta_ndc']} "
                f"delta_px={row['delta_px']} ndc_per_unit={row['ndc_per_unit']}"
            )
        print()

    if "repeat" in sections:
        print("== ActiveTrack 同一 seed 连续 reset ==")
        for row in probe_repeat(repeats=args.repeats):
            print(f"  repeat={row['repeat']} ndc={row['target_ndc']} err={row['error_px']}px")
        print()

    if "paired" in sections:
        print(f"== paired: oracle vs track()，{args.steps} 步/次 ==")
        rows = probe_paired(_parse_ints(args.pins), args.steps)
        oracle = [r for r in rows if r["controller"] == "oracle"]
        expert = [r for r in rows if r["controller"] == "track()"]
        print()
        print(
            f"oracle   mean_px {np.mean([r['mean_px'] for r in oracle]):.2f}  "
            f"lost {sum(r['lost'] for r in oracle)}/{len(oracle)}"
        )
        print(
            f"track()  mean_px {np.mean([r['mean_px'] for r in expert]):.2f}  "
            f"lost {sum(r['lost'] for r in expert)}/{len(expert)}"
        )
        print(f"same_track {sum(r['same_track'] for r in oracle)}/{len(oracle)}")

    print(f"\ntotal {time.perf_counter() - started:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())