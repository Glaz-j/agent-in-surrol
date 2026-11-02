"""阶段 5 自检：PyRUA-Lean 插件安装、host 契约与结果消费。

不调用任何 LLM。它验证 ⑤ 里除了「模型写程序」之外的全部环节：

1. ``repro.pyrualean_plugin.install --check`` 通过（插件已装进 PyRUA-Lean）；
2. ``pyrualean.hosts.surrol_native`` 的 ``Cell`` / ``boot`` / ``dump_card`` /
   ``run_episode`` 能跑完一局，并写出带 ``pyrualean-episode-v2`` 的
   ``result.json``；
3. ``pyrualean.evaluation.metrics.load_episode_result`` / ``summarize`` 能读这份
   结果（``compare.py`` 消费的就是它们）。

三个任务覆盖三种后端形态：PSM 位置伺服（NeedleReach）、ECM 位置伺服
（ECMReach）、ECM 相机闭环（StaticTrack）。策略都是阶段 1–4 已经调好的专家
写法，所以「跑通」与「成功」可以分开看：跑不通是集成问题，跑输是策略问题。

用法::

    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_plugin
    envs/surrol-py311/bin/python -m repro.code_as_action.selftest_plugin --task StaticTrack --seeds 0-2
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from typing import Any

#: 每个任务的专家策略源码。三种形态各一个。
POLICIES: dict[str, str] = {
    "NeedleReach": (
        "def run(robo):\n"
        "    st = robo.state()\n"
        "    robo.move_to(list(st.desired_goal), gripper=1.0, max_steps=st.steps_left)\n"
    ),
    "ECMReach": (
        "def run(robo):\n"
        "    st = robo.state()\n"
        "    robo.move_to(list(st.desired_goal), max_steps=st.steps_left)\n"
    ),
    "StaticTrack": (
        "def run(robo):\n"
        "    st = robo.state()\n"
        "    robo.track(steps=st.steps_left)\n"
    ),
}


def _parse_seeds(text: str) -> list[int]:
    if "-" in text:
        lo, hi = text.split("-", 1)
        return list(range(int(lo), int(hi) + 1))
    return [int(part) for part in text.split(",") if part.strip()]


def run_cell(task: str, seed: int, out_dir: Path, policy_dir: Path) -> dict[str, Any]:
    """Run one (task, seed) through the installed host and return ``result.json``."""
    from pyrualean.hosts import surrol_native as host

    policy = policy_dir / f"{task}_s{seed}.py"
    policy.write_text(POLICIES[task], encoding="utf-8")
    cell = host.Cell(task=task, seed=seed).with_budget()
    return host.run_episode(policy, cell, out_dir)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", action="append", choices=sorted(POLICIES),
                        help="可重复；默认三个任务各一局")
    parser.add_argument("--seeds", default="0", help="'0' / '0,3' / '0-2'")
    parser.add_argument("--out", type=Path, default=None, help="结果根目录（默认临时目录）")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    from ..pyrualean_plugin import install

    if install.install(check=True) != 0:
        print("插件未安装：先跑 `python -m repro.pyrualean_plugin.install`")
        return 2

    tasks = tuple(args.task) if args.task else tuple(POLICIES)
    seeds = _parse_seeds(args.seeds)
    root = args.out.resolve() if args.out else Path(tempfile.mkdtemp(prefix="surrol-plugin-"))
    policy_dir = root / "_policies"
    policy_dir.mkdir(parents=True, exist_ok=True)

    from pyrualean.evaluation.metrics import load_episode_result, summarize

    rows: list[dict[str, Any]] = []
    for task in tasks:
        for seed in seeds:
            out_dir = root / f"{task}_s{seed}"
            result = run_cell(task, seed, out_dir, policy_dir)
            row = {
                "task": task,
                "seed": seed,
                "backend": result["backend"],
                "status": result["status"],
                "success": bool(result["environment_success"]),
                "calls": result["calls"],
                "env_steps": result["env_steps"],
                "goal_dist": (result.get("outcome") or {}).get("goal_dist"),
                "out": str(out_dir),
            }
            rows.append(row)
            if not args.json:
                print(
                    f"{task:13s} seed={seed:<3d} {row['backend']:10s} "
                    f"status={row['status']:10s} success={str(row['success']):5s} "
                    f"calls={row['calls']:<2d} env_steps={row['env_steps']:<4d} "
                    f"goal_dist={row['goal_dist']}"
                )

    records = [load_episode_result(row["out"]) for row in rows]
    summary = summarize(records)
    if args.json:
        print(json.dumps({"episodes": rows, "summary": summary}, indent=2, ensure_ascii=False))
    else:
        print()
        print(
            f"summarize(): {summary['episodes']} episodes, "
            f"native_sr={summary['native_sr']} "
            f"({summary['native_sr_denominator']} judged), "
            f"mean_env_steps={summary['mean_env_steps']}, "
            f"statuses={summary['statuses']}"
        )
        print(f"results under: {root}")
    return 0 if all(row["success"] for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())