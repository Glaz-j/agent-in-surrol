"""手工专家策略：验证图像管线足以完成两个 ECM 跟踪任务。

和 ``selftest_ecm.py`` 同一个用途，但这两个任务的观测不是坐标，而是
**渲染掩膜里目标方块的像素质心**：

    给定 ``look()`` / ``track()`` / ``cvc()`` 这几个原语，一个称职的程序员
    能不能在预算内把目标压在画面中心？

两个任务问的不是同一件事，所以验收口径也不同：

``StaticTrack``（目标不动，50 步）
    成功判据是 ``|质心| < 0.01`` NDC（≈1.28 px）。这是一次**定位**问题：
    调用一次 ``track()``，episode 会在 15–25 步内自己成功。

``ActiveTrack``（目标每步被推 10 个物理步，500 步）
    **没有 success 这个概念**（``info['is_success']`` 恒为 0），``done=True``
    表示目标跑出视野 —— 是失败。所以这里的"专家"就是**全程跟住**：
    ``lost=False`` 即通过，``mean_px`` 是质量分。

还有一个坑：``ActiveTrack`` 的 ``Trajectory(..., seed=None)`` 会用系统熵重种
全局 numpy RNG，**同一个 seed 每次跑出来的目标轨迹都不一样**。这个任务的
"seed" 只是名义上的，必须用重复次数来统计。

用法::

    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_track
    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_track --task StaticTrack --seeds 0-39
    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_track --task ActiveTrack --seeds 0-9
"""

from __future__ import annotations

import argparse
import json
import time
from typing import Any

from pyrualean._backend import EpisodeFinished

from .surrol_ecm_adapter import EcmBackend, EcmRobot

TASKS = ("StaticTrack", "ActiveTrack")


def expert_static_track(robo: EcmRobot, log: dict[str, Any]) -> None:
    """把画面里那个不动的目标方块拖到正中心。

    一次 ``look()`` 拿到起点，然后一次 ``track()`` 跑完剩下的预算。

    ``tol_px`` 取 0.6（= 0.0047 NDC），比任务自己的 1.28 px 成功半径更紧：
    ``track()`` 是比例控制，停下来的时候还剩一点残差，留够余量才能保证
    ``_is_success`` 在停止前就已经触发。

    目标在 reset 之后就可能在画面外（seed 4 实测质心 1.279 NDC，远在
    视野外）。这种情况下 ``look().in_view`` 是 False、数值来自世界坐标投影，
    ``track()`` 照样能把它转回来 —— 不要因为 ``in_view=False`` 就以为没救了。
    """

    st = robo.state()
    log["start"] = {
        "in_view": st.in_view,
        "ndc": [round(float(v), 4) for v in (st.target_ndc or ())],
        "err_px": None if st.image_err_px is None else round(st.image_err_px, 2),
        "steps_left": st.steps_left,
    }
    track = robo.track(steps=st.steps_left, tol_px=0.6)
    log["track"] = {
        "ok": track.ok,
        "success": track.success,
        "steps_used": track.steps_used,
        "start_px": track.start_px,
        "final_px": track.final_px,
    }


def expert_active_track(robo: EcmRobot, log: dict[str, Any]) -> None:
    """跟住一个一直在动的目标，直到预算用完。

    这里没有"成功"这个事件：目标每步都被 ``_step_callback`` 沿 B 样条轨迹
    推 10 个物理步，平均每步在像面上移动约 3.9 px，而相机的单步上限是
    5.8 px —— 只比目标快一点点。所以策略只有一条：**一直朝误差方向满速追**。

    两个数值上的理由，决定了不能"走近了再歇"：

    * 目标不会停，任何一次停顿都会被立刻拉开；
    * 官方 oracle 的增益偏小（``0.5 * pinv(L) * homo_delta``，5.5 px 的误差只
      给出 0.05 的动作），跟得动但一直落后，实测平均 8.4–19.7 px。同一批
      episode 上 ``track()`` 的增益是它的 3–4 倍。

    ``lost=True`` 才是失败（目标跑出视野，episode 当场结束），这时不要再发
    任何动作。
    """

    st = robo.state()
    log["start"] = {
        "in_view": st.in_view,
        "ndc": [round(float(v), 4) for v in (st.target_ndc or ())],
        "err_px": None if st.image_err_px is None else round(st.image_err_px, 2),
        "steps_left": st.steps_left,
    }
    track = robo.track(steps=st.steps_left)
    log["track"] = {
        "lost": track.lost,
        "steps_used": track.steps_used,
        "start_px": track.start_px,
        "final_px": track.final_px,
        "mean_px": track.mean_px,
        "worst_px": track.worst_px,
        "truncated": track.truncated,
    }


POLICIES = {
    "StaticTrack": expert_static_track,
    "ActiveTrack": expert_active_track,
}


def run_cell(task: str, seed: int) -> dict[str, Any]:
    """跑一个 (task, seed) 单元，返回可序列化的结果。"""

    backend = EcmBackend(task, seed=seed)
    try:
        robo = EcmRobot(backend)
        started = time.perf_counter()
        log: dict[str, Any] = {"start_step": robo.state().step}
        try:
            POLICIES[task](robo, log)
        except EpisodeFinished as exc:  # 成功即终止，是 PyRUA-Lean 的正常语义
            log["finished"] = exc.reason

        final = robo.state()
        if task == "StaticTrack":
            passed = bool(final.success)
            score = round(float(final.image_err_px or 0.0), 3)
        else:
            passed = not final.lost
            score = log.get("track", {}).get("mean_px")
        log.update(
            {
                "task": task,
                "seed": seed,
                "success": passed,
                "score": score,
                "step": final.step,
                "steps_left": final.steps_left,
                "lost": final.lost,
                "elapsed_s": round(time.perf_counter() - started, 2),
            }
        )
        return log
    finally:
        backend.close()


def _parse_seeds(text: str) -> list[int]:
    if "-" in text:
        lo, hi = text.split("-", 1)
        return list(range(int(lo), int(hi) + 1))
    return [int(part) for part in text.split(",") if part.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", action="append", choices=TASKS, help="可重复；默认全部")
    parser.add_argument("--seeds", default="0-9", help="如 0-9 或 0,3,7")
    parser.add_argument("--json", action="store_true", help="只输出 JSON")
    parser.add_argument("--verbose", action="store_true", help="打印每个阶段")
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
                extra = (
                    f"err_px={row['score']:.2f}"
                    if task == "StaticTrack"
                    else f"mean_px={row['score']} lost={row['lost']}"
                )
                print(
                    f"{task:13s} seed={seed:<3d} success={str(row['success']):5s} "
                    f"steps={row['step']:<3d} {extra}"
                )
                if args.verbose:
                    for key in ("start", "track", "finished"):
                        if key in row:
                            print(f"    {key}: {row[key]}")

    if not args.json:
        print()
        for task in tasks:
            group = [r for r in rows if r["task"] == task]
            hits = sum(bool(r["success"]) for r in group)
            steps = [r["step"] for r in group]
            if task == "StaticTrack":
                scores = "–"
            else:
                vals = [r["score"] for r in group if r["score"] is not None]
                scores = f"mean_px {sum(vals) / len(vals):.1f}" if vals else "–"
            print(
                f"{task:13s} {hits}/{len(group)}  "
                f"steps min/med/max={min(steps)}/{sorted(steps)[len(steps) // 2]}/{max(steps)}  "
                f"{scores}"
            )
        print(f"total {time.perf_counter() - started:.1f}s")
    else:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0 if all(r["success"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())