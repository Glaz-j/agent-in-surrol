"""批量跑标准 agent loop：每个任务一局 ``pyrualean.play``，产物落到 ``runs/play/``。

阶段 ⑤ 只证明了「接口通」；这个脚本负责证明「**跑量**」：把 10 个任务逐个交给
真实 LLM，按 ``play.py`` 的标准流程（沙箱写程序 → 调原语 → 看结果 → 自己修）
跑完一局，并把可以直接复算的产物留在仓库里。

为什么不在一进程里连跑：PyBullet 的仿真状态是进程级的，``play.py`` 还会
``os.chdir(workspace)``。一局一个子进程，两件事都不用处理。

用法::

    export PYTHONPATH=$PWD:resources/external/PyRUA-Lean-main/src
    envs/surrol-py311/bin/python -m repro.code_as_action.play_suite --tasks ECMReach NeedleReach
    envs/surrol-py311/bin/python -m repro.code_as_action.play_suite            # 全部 10 个
    envs/surrol-py311/bin/python -m repro.code_as_action.play_suite --summary-only

``--resume`` 会跳过已经有 ``result.json`` 的 cell，便于把中断的一批接着跑完。
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]

#: 任务 → PyRUA-Lean 的 robot 名。两个 adapter 各自的 ``SUPPORTED_TASKS``。
PSM_TASKS = (
    "NeedleReach",
    "NeedlePick",
    "GauzeRetrieve",
    "PegTransfer",
    "NeedleRegrasp",
    "BiPegTransfer",
)
ECM_TASKS = ("ECMReach", "MisOrient", "StaticTrack", "ActiveTrack")
ALL_TASKS = PSM_TASKS + ECM_TASKS


def robot_for(task: str) -> str:
    return "surrol_ecm" if task in ECM_TASKS else "surrol"


def _parse_seeds(text: str) -> list[int]:
    if "-" in text:
        lo, hi = text.split("-", 1)
        return list(range(int(lo), int(hi) + 1))
    return [int(part) for part in text.split(",") if part.strip()]


def _command(task: str, seed: int, out_dir: Path, args: argparse.Namespace) -> list[str]:
    return [
        sys.executable,
        "-m",
        "pyrualean.play",
        "--robot",
        robot_for(task),
        "--arm",
        "cells",
        "--task",
        task,
        "--seed",
        str(seed),
        "--out",
        str(out_dir),
        "--runtime",
        args.runtime,
        "--model",
        args.model,
        "--budget-s",
        str(args.budget_s),
        "--max-turns",
        str(args.max_turns),
    ]


def run_one(task: str, seed: int, args: argparse.Namespace) -> dict[str, Any]:
    stem = f"{task}_s{seed}{args.tag}"
    out_dir = args.out / stem
    log_path = args.out / f"{stem}.log"
    if args.resume and (out_dir / "result.json").exists():
        print(f"skip {task} s{seed}: result.json exists", flush=True)
        _compress_events(out_dir)
        return _row(task, seed, out_dir, log_path)

    out_dir.parent.mkdir(parents=True, exist_ok=True)
    cmd = _command(task, seed, out_dir, args)
    started = time.perf_counter()
    env = dict(os.environ)
    with log_path.open("w", encoding="utf-8") as log:
        log.write("$ " + " ".join(cmd) + "\n")
        log.flush()
        try:
            proc = subprocess.run(
                cmd,
                cwd=REPO_ROOT,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=args.timeout_s,
            )
            code: int | None = proc.returncode
        except subprocess.TimeoutExpired:
            log.write(f"\n[play_suite] wall clock {args.timeout_s:.0f}s expired\n")
            code = None
    _compress_events(out_dir)
    row = _row(task, seed, out_dir, log_path)
    row["exit_code"] = code
    row["wall_s"] = round(time.perf_counter() - started, 1)
    return row


def _compress_events(out_dir: Path) -> None:
    """把 ``*_events.jsonl`` 压成 ``.gz``。

    SDK 的流式事件是 token 级的：一局 PSM 任务能写 3 万行 SystemMessage、
    接近 10 MB，而真正的信息（AssistantMessage / UserMessage）只占几行。
    压缩是无损的，10 MB → 1.2 MB，仓库里还留得住原始记录。
    """
    for path in out_dir.glob("*_events.jsonl"):
        gz = path.with_name(path.name + ".gz")
        with path.open("rb") as src, gzip.open(gz, "wb", compresslevel=9) as dst:
            shutil.copyfileobj(src, dst)
        path.unlink()


def _row(task: str, seed: int, out_dir: Path, log_path: Path) -> dict[str, Any]:
    row: dict[str, Any] = {
        "task": task,
        "seed": seed,
        "robot": robot_for(task),
        "out": str(out_dir.relative_to(REPO_ROOT)) if out_dir.is_relative_to(REPO_ROOT) else str(out_dir),
        "log": str(log_path.relative_to(REPO_ROOT)) if log_path.is_relative_to(REPO_ROOT) else str(log_path),
    }
    path = out_dir / "result.json"
    if not path.exists():
        row.update(status="missing", success=None)
        return row
    result = json.loads(path.read_text(encoding="utf-8"))
    generation = result.get("generation") or {}
    finish = result.get("finish") or {}
    row.update(
        budget_s=result.get("timeout_s"),
        budget_mode=result.get("budget_mode"),
        max_turns=result.get("max_turns"),
        status=result.get("status"),
        success=bool(result.get("environment_success")),
        calls=result.get("calls"),
        stateful_calls=result.get("stateful_calls"),
        env_steps=result.get("env_steps"),
        tool_turns=result.get("tool_turns"),
        planner_attempts=result.get("planner_attempts"),
        finish_status=finish.get("status"),
        finish_summary=(finish.get("summary") or "")[:400],
        total_tokens=generation.get("total_tokens"),
        duration_s=generation.get("duration_s"),
        errors=generation.get("errors") or [],
        notes=result.get("notes") or [],
        reason=result.get("reason"),
    )
    outcome = result.get("outcome") or {}
    if outcome:
        row["outcome"] = {k: outcome.get(k) for k in ("goal_dist", "step", "holding", "lost") if k in outcome}
    return row


def _summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    judged = [r for r in rows if r.get("success") is not None]
    hits = sum(1 for r in judged if r["success"])
    tokens = [r["total_tokens"] for r in rows if r.get("total_tokens")]
    return {
        "episodes": len(rows),
        "judged": len(judged),
        "native_sr": round(hits / len(judged), 4) if judged else None,
        "successes": hits,
        "total_tokens": sum(tokens) if tokens else None,
        "mean_tokens": round(sum(tokens) / len(tokens)) if tokens else None,
    }


_DIR_RE = None


#: Directory tags that are kept for the record but excluded from the headline
#: summary: earlier budget settings (``_b600`` / ``_b1200``) and episodes that
#: were rerun because the harness cut them off (``_timeout``).
HISTORICAL_TAGS = ("_b600", "_b1200", "_timeout")


def _scan_rows(out_dir: Path) -> list[dict[str, Any]]:
    """Rebuild the row list from what is on disk (``--summary-only``)."""
    import re

    global _DIR_RE
    if _DIR_RE is None:
        _DIR_RE = re.compile(r"^(?P<task>.+)_s(?P<seed>\d+)(?P<tag>.*)$")
    order = {name: i for i, name in enumerate(ALL_TASKS)}
    rows: list[dict[str, Any]] = []
    for path in sorted(out_dir.iterdir()):
        if not path.is_dir() or not (path / "result.json").exists():
            continue
        match = _DIR_RE.match(path.name)
        if not match:
            continue
        task = match.group("task")
        if any(mark in path.name for mark in HISTORICAL_TAGS):
            continue
        rows.append(_row(task, int(match.group("seed")), path, out_dir / f"{path.name}.log"))
        rows[-1]["tag"] = match.group("tag")
    rows.sort(key=lambda r: (order.get(r["task"], 99), r["seed"], r.get("tag") or ""))
    return rows


def _write_summary(rows: list[dict[str, Any]], out_dir: Path) -> dict[str, Any]:
    summary = _summarise(rows)
    payload = {"summary": summary, "episodes": rows}
    (out_dir / "summary.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    lines = [
        "# 标准 agent loop 跑局汇总",
        "",
        f"共 {summary['episodes']} 局，判定的 {summary['judged']} 局里成功 {summary['successes']} 局"
        f"（native_sr = {summary['native_sr']}）。",
        "",
        "| 任务 | robot | 预算 | status | 环境成功 | tool turns | env steps | tokens |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        budget = r.get("budget_s")
        budget_txt = f"{budget:.0f}s / {r.get('max_turns')} turns" if budget else "—"
        name = r["task"] + (r.get("tag") or "")
        lines.append(
            f"| {name} | {r['robot']} | {budget_txt} | {r.get('status')} | "
            f"{'✅' if r.get('success') else ('—' if r.get('success') is None else '❌')} | "
            f"{r.get('tool_turns') if r.get('tool_turns') is not None else '—'} | "
            f"{r.get('env_steps') if r.get('env_steps') is not None else '—'} | "
            f"{r.get('total_tokens') if r.get('total_tokens') is not None else '—'} |"
        )
    lines.append("")
    lines.append("每局的 `prompt.txt` / `calls.jsonl` / `tool_turns.json` / `result.json` "
                 "都在同目录下，可以从头复算。")
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", nargs="+", choices=ALL_TASKS, default=None,
                        help="默认跑全部 10 个任务")
    parser.add_argument("--seeds", default="0", help="'0' / '0,3' / '0-2'")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "runs" / "play")
    parser.add_argument("--runtime", default="claude", choices=("claude", "codex", "openai"))
    parser.add_argument("--model", default=os.environ.get("ANTHROPIC_MODEL", "gpt-6-astra"))
    parser.add_argument("--budget-s", type=float, default=600.0)
    parser.add_argument("--max-turns", type=int, default=40)
    parser.add_argument("--timeout-s", type=float, default=1500.0,
                        help="子进程兜底超时（play 自己的 budget-s 到不了这里时可以强杀）")
    parser.add_argument(
        "--tag",
        default="",
        help="目录名后缀，给重跑用（如 _b1200 → NeedleRegrasp_s0_b1200），不覆盖上一轮",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=1,
        help="并行局数（一局一子进程；PyBullet 每进程独立，4 核建议 2）",
    )
    parser.add_argument("--resume", action="store_true", help="跳过已有 result.json 的 cell")
    parser.add_argument("--summary-only", action="store_true", help="只重写汇总，不跑新局")
    args = parser.parse_args(argv)

    args.out = args.out.resolve()
    tasks = tuple(args.tasks) if args.tasks else ALL_TASKS
    seeds = _parse_seeds(args.seeds)

    rows: list[dict[str, Any]] = []
    if not args.summary_only:
        cells = [(task, seed) for task in tasks for seed in seeds]
        if args.jobs > 1:
            from concurrent.futures import ThreadPoolExecutor, as_completed

            order = {name: i for i, name in enumerate(ALL_TASKS)}
            with ThreadPoolExecutor(max_workers=args.jobs) as pool:
                pending = {pool.submit(run_one, task, seed, args): (task, seed) for task, seed in cells}
                for future in as_completed(pending):
                    task, seed = pending[future]
                    row = future.result()
                    rows.append(row)
                    print(
                        f"[{len(rows)}/{len(cells)}] {task} s{seed} "
                        f"status={row.get('status')} success={row.get('success')} "
                        f"turns={row.get('tool_turns')} steps={row.get('env_steps')}",
                        flush=True,
                    )
            rows.sort(key=lambda r: (order.get(r["task"], 99), r["seed"]))
        else:
            for task, seed in cells:
                print(f"== {task} seed={seed} ({robot_for(task)})", flush=True)
                row = run_one(task, seed, args)
                rows.append(row)
                print(
                    f"   status={row.get('status')} success={row.get('success')} "
                    f"turns={row.get('tool_turns')} steps={row.get('env_steps')} "
                    f"attempts={row.get('planner_attempts')}",
                    flush=True,
                )
    else:
        rows = _scan_rows(args.out)

    summary = _write_summary(rows, args.out)
    print()
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if summary["native_sr"] == 1.0 else 1


if __name__ == "__main__":
    raise SystemExit(main())