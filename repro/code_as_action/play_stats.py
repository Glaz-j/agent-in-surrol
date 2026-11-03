"""把 ``runs/play/`` 里逐局的 ``result.json`` 汇总成分任务的成功率表。

单局成败不能直接和 RL/BC 的「50 个 episode 里过 45 个」比：分母是 1 时，
95% 置信区间宽到没有意义。这个脚本按任务聚合，并给出 Wilson 区间，
让「10/10」和「9/10」的差别能被看见。

用法::

    envs/surrol-py311/bin/python -m repro.code_as_action.play_stats
    envs/surrol-py311/bin/python -m repro.code_as_action.play_stats --json
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]

#: 任务顺序（与 host 一致），用来稳定输出。
TASKS = (
    "NeedleReach",
    "NeedlePick",
    "GauzeRetrieve",
    "PegTransfer",
    "NeedleRegrasp",
    "BiPegTransfer",
    "ECMReach",
    "MisOrient",
    "StaticTrack",
    "ActiveTrack",
)


def wilson(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    if total == 0:
        return (0.0, 0.0)
    p = successes / total
    denom = 1.0 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


#: 目录名里带这些后缀的是早期 600 s / 1200 s 预算的历史记录，不进统一口径的分母。
#: 统一口径 = 每个任务 10 个 seed、单臂与 ECM 600 s、双臂 1200 s。
HISTORICAL = ("_b600", "_b1200", "_timeout")


def collect(root: Path) -> list[dict[str, Any]]:
    """One row per episode directory that has a ``result.json``."""
    rows: list[dict[str, Any]] = []
    for path in sorted(root.iterdir()):
        result_path = path / "result.json"
        if not path.is_dir() or not result_path.exists():
            continue
        if any(mark in path.name for mark in HISTORICAL):
            continue
        result = json.loads(result_path.read_text(encoding="utf-8"))
        generation = result.get("generation") or {}
        rows.append(
            {
                "dir": path.name,
                "task": result.get("task"),
                "seed": result.get("seed"),
                "robot": result.get("robot"),
                "status": result.get("status"),
                "success": result.get("environment_success"),
                "budget_s": result.get("timeout_s"),
                "tool_turns": result.get("tool_turns"),
                "env_steps": result.get("env_steps"),
                "calls": result.get("calls"),
                "tokens": generation.get("total_tokens"),
                "wall_s": result.get("total_wall_s"),
            }
        )
    return rows


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 1) if values else None


def summarise(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group by task; a timeout still counts as a failed episode."""
    out: list[dict[str, Any]] = []
    for task in TASKS:
        group = [r for r in rows if r["task"] == task]
        if not group:
            continue
        n = len(group)
        hits = sum(1 for r in group if r["success"])
        low, high = wilson(hits, n)
        tokens = [r["tokens"] for r in group if r.get("tokens")]
        out.append(
            {
                "task": task,
                "n": n,
                "successes": hits,
                "success_rate": round(hits / n, 3),
                "ci95": [round(low, 3), round(high, 3)],
                "timeouts": sum(1 for r in group if r["status"] == "timeout"),
                "mean_turns": _mean([r["tool_turns"] for r in group if r.get("tool_turns") is not None]),
                "mean_steps": _mean([r["env_steps"] for r in group if r.get("env_steps") is not None]),
                "mean_wall_s": _mean([r["wall_s"] for r in group if r.get("wall_s") is not None]),
                "mean_tokens": _mean(tokens),
                "budget_s": sorted({r["budget_s"] for r in group if r.get("budget_s")}),
                "seeds": sorted(r["seed"] for r in group if r.get("seed") is not None),
            }
        )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT / "runs" / "play")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    rows = collect(args.root)
    table = summarise(rows)
    if args.json:
        print(json.dumps({"episodes": len(rows), "tasks": table}, indent=2, ensure_ascii=False))
        return 0

    print(f"{'task':15s} {'n':>3s} {'ok':>3s} {'rate':>6s} {'95% CI':>14s} "
          f"{'budget':>6s} {'t/o':>4s} {'turns':>6s} {'steps':>6s} {'wall_s':>7s} {'tokens':>8s}")
    total_n = total_hits = 0
    for row in table:
        ci = f"[{row['ci95'][0]:.2f}, {row['ci95'][1]:.2f}]"
        print(
            f"{row['task']:15s} {row['n']:3d} {row['successes']:3d} "
            f"{row['success_rate']:6.2f} {ci:>14s} {str(row['budget_s']):>6s} {row['timeouts']:4d} "
            f"{str(row['mean_turns']):>6s} {str(row['mean_steps']):>6s} "
            f"{str(row['mean_wall_s']):>7s} {str(row['mean_tokens']):>8s}"
        )
        total_n += row["n"]
        total_hits += row["successes"]
    low, high = wilson(total_hits, total_n)
    print(
        f"{'ALL':15s} {total_n:3d} {total_hits:3d} {total_hits / total_n:6.2f} "
        f"{f'[{low:.2f}, {high:.2f}]':>14s}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())