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

新批次冻结 manifest；``--resume`` 只接受相同配置和源码，保留每个终结尝试，
不覆盖失败。主成功率以预先计划的全部 cell 为分母，增量汇总显示缺失项。
"""

from __future__ import annotations

import argparse
import contextlib
import gzip
import hashlib
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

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
BIMANUAL_TASKS = ("NeedleRegrasp", "BiPegTransfer")
MANIFEST_SCHEMA = "pyrua-surrol-suite-v1"


def robot_for(task: str) -> str:
    return "surrol_ecm" if task in ECM_TASKS else "surrol"


def _parse_seeds(text: str) -> list[int]:
    if "-" in text:
        lo, hi = text.split("-", 1)
        values = list(range(int(lo), int(hi) + 1))
    else:
        values = [int(part) for part in text.split(",") if part.strip()]
    if not values or any(seed < 0 for seed in values) or len(set(values)) != len(values):
        raise ValueError("seeds must be a nonempty sequence of unique nonnegative integers")
    return values


def _budget(task: str, args: argparse.Namespace) -> float:
    if task in BIMANUAL_TASKS and args.bimanual_budget_s is not None:
        return args.bimanual_budget_s
    return args.budget_s


def _command(task: str, seed: int, out_dir: Path, args: argparse.Namespace) -> list[str]:
    command = [
        sys.executable,
        "-m",
        "pyrualean.play",
        "--robot",
        robot_for(task),
        "--arm",
        args.arm,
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
        str(_budget(task, args)),
        "--max-turns",
        str(args.max_turns),
        "--feedback", args.feedback,
        "--images", args.images,
        "--reasoning", args.reasoning,
        "--primitives", args.primitives,
    ]
    if args.base_url:
        command += ["--base-url", args.base_url]
    if args.api_key_env:
        command += ["--api-key-env", args.api_key_env]
    if args.max_programs is not None:
        command += ["--max-programs", str(args.max_programs)]
    if args.runtime == "openai":
        command += [
            "--openai-max-tokens", str(args.openai_max_tokens),
            "--openai-nudges", str(args.openai_nudges),
            "--openai-timeout-s", str(args.openai_timeout_s),
            "--openai-extra-body", json.dumps(args.openai_extra_body, sort_keys=True),
            "--openai-tool-choice", args.openai_tool_choice,
        ]
        if args.openai_temperature is not None:
            command += ["--openai-temperature", str(args.openai_temperature)]
    return command


def _atomic_json(path: Path, payload: Any) -> None:
    temporary = path.with_name(path.name + f".{os.getpid()}.tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


@contextlib.contextmanager
def _suite_lock(out_dir: Path):
    """A kernel lock, not a stale lock-file heuristic; released on process exit."""
    with (out_dir / ".suite.lock").open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            handle.write(b"0")
            handle.flush()
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise RuntimeError("another runner currently owns this suite") from exc
        else:
            import fcntl
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise RuntimeError("another runner currently owns this suite") from exc
        try:
            yield
        finally:
            if os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _git_head(path: Path) -> str | None:
    proc = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else None


def _fingerprint(paths: list[Path], root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(set(paths)):
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(b"\0")
        # Checkout line endings do not change Python/Markdown semantics.
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
        digest.update(b"\0")
    return digest.hexdigest()


def _source_identity() -> dict[str, Any]:
    files = list((REPO_ROOT / "repro").rglob("*.py"))
    files += list((REPO_ROOT / "repro" / "code_as_action" / "knowledge").glob("*.md"))
    files += list(REPO_ROOT.glob("requirements*.txt"))
    result: dict[str, Any] = {"adapter_sha256": _fingerprint(files, REPO_ROOT)}
    for label, relative in (
        ("surrol", "resources/official_code/SurRoL"),
        ("pyrualean", "resources/external/PyRUA-Lean-main"),
    ):
        root = REPO_ROOT / relative
        result[label + "_commit"] = _git_head(root)
        source_root = root / "src" if label == "pyrualean" else root / "surrol"
        source_files = list(source_root.rglob("*.py")) + list(source_root.rglob("*.md"))
        result[label + "_source_sha256"] = _fingerprint(source_files, root)
    return result


def _configuration(args: argparse.Namespace) -> dict[str, Any]:
    keys = (
        "runtime", "model", "arm", "budget_s", "bimanual_budget_s", "max_turns",
        "timeout_s", "feedback", "images", "reasoning", "primitives", "max_programs",
        "base_url", "api_key_env", "openai_max_tokens", "openai_nudges",
        "openai_timeout_s", "openai_extra_body", "openai_tool_choice", "openai_temperature",
        "tag", "jobs",
    )
    config = {key: getattr(args, key) for key in keys}
    config["runtime_environment"] = {
        key: os.environ.get(key) for key in (
            "PYRUALEAN_OPENAI_RETRIES", "PYRUALEAN_RATE_LIMIT_MAX_WAIT_S",
            "PYRUALEAN_CLAUDE_CLI", "PYRUALEAN_CODEX_BIN", "CODEX_AUTO_COMPACT_TOKEN_LIMIT",
        )
    }
    return config


def _make_manifest(args: argparse.Namespace, tasks: tuple[str, ...], seeds: list[int]) -> dict[str, Any]:
    identity = {
        "schema": MANIFEST_SCHEMA,
        "config": _configuration(args),
        "cells": [{"task": task, "seed": seed, "budget_s": _budget(task, args)}
                  for task in tasks for seed in seeds],
        "source": _source_identity(),
        "python": {"executable": sys.executable, "version": platform.python_version()},
    }
    signature = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    return dict(identity, manifest_sha256=signature, created_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                repo_commit=_git_head(REPO_ROOT))


def _prepare_manifest(args: argparse.Namespace, tasks: tuple[str, ...], seeds: list[int]) -> dict[str, Any]:
    desired = _make_manifest(args, tasks, seeds)
    path = args.out / "manifest.json"
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if not args.resume:
            raise ValueError("suite already exists; use --resume with the identical configuration")
        identity = {key: saved.get(key) for key in ("schema", "config", "cells", "source", "python")}
        actual = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
        if saved.get("manifest_sha256") != actual:
            raise ValueError("resume refused: saved manifest checksum is invalid")
        if actual != desired["manifest_sha256"]:
            raise ValueError("resume refused: configuration, cell plan, Python or executable source changed")
        return saved
    if args.out.exists() and any(p.is_dir() for p in args.out.iterdir()):
        raise ValueError("refusing to adopt existing episode directories without a manifest; use a new --out")
    args.out.mkdir(parents=True, exist_ok=True)
    _atomic_json(path, desired)
    return desired


def _validate_result(task: str, seed: int, result: dict[str, Any], args: argparse.Namespace) -> None:
    expected = {
        "task": task, "seed": seed, "model": args.model, "arm": args.arm,
        "feedback": args.feedback, "images": args.images, "max_turns": args.max_turns,
        "timeout_s": _budget(task, args), "reasoning_effort": args.reasoning,
    }
    wrong = [key for key, value in expected.items() if result.get(key) != value]
    if (result.get("host") or {}).get("runtime") != args.runtime:
        wrong.append("host.runtime")
    if wrong:
        raise ValueError(f"resume refused for {task} s{seed}: result differs in {', '.join(wrong)}")


def run_one(task: str, seed: int, args: argparse.Namespace) -> dict[str, Any]:
    stem = f"{task}_s{seed}{args.tag}"
    out_dir = args.out / stem
    log_path = args.out / f"{stem}.log"
    if out_dir.exists():
        result_path = out_dir / "result.json"
        execution_path = out_dir / "suite-execution.json"
        if not args.resume:
            raise ValueError(f"refusing to overwrite {out_dir}")
        if execution_path.exists():
            execution = json.loads(execution_path.read_text(encoding="utf-8"))
            if execution.get("manifest_sha256") != args.manifest_sha256:
                raise ValueError(f"resume refused: manifest mismatch in {out_dir}")
            if result_path.exists():
                _validate_result(task, seed, json.loads(result_path.read_text(encoding="utf-8")), args)
            print(f"skip {task} s{seed}: previous attempt is terminal", flush=True)
            return _row(task, seed, out_dir, log_path)
        # No terminal record is not evidence that a previous process stopped.
        raise ValueError(f"{out_dir} has no terminal suite-execution.json; inspect its process before recovery")

    out_dir.mkdir(parents=True, exist_ok=False)
    cmd = _command(task, seed, out_dir, args)
    started = time.perf_counter()
    env = dict(os.environ)
    with log_path.open("w", encoding="utf-8") as log:
        log.write("$ " + " ".join(cmd) + "\n")
        log.flush()
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=REPO_ROOT,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=(os.name != "nt"),
            )
            _atomic_json(out_dir / "suite-process.json", {
                "pid": proc.pid, "runner_pid": os.getpid(), "manifest_sha256": args.manifest_sha256,
                "task": task, "seed": seed, "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            })
            code: int | None = proc.wait(timeout=args.timeout_s)
        except subprocess.TimeoutExpired:
            if os.name != "nt":
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
            proc.wait()
            log.write(f"\n[play_suite] wall clock {args.timeout_s:.0f}s expired\n")
            code = None
        except OSError as exc:
            log.write(f"\n[play_suite] launch error: {type(exc).__name__}: {exc}\n")
            code = -1
    _atomic_json(out_dir / "suite-execution.json", {
        "manifest_sha256": args.manifest_sha256,
        "exit_code": code, "wall_s": round(time.perf_counter() - started, 1),
        "terminal": "outer_timeout" if code is None else ("launch_error" if code == -1 else "exited"),
    })
    _compress_events(out_dir)
    row = _row(task, seed, out_dir, log_path)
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
    execution_path = out_dir / "suite-execution.json"
    if execution_path.exists():
        row.update(json.loads(execution_path.read_text(encoding="utf-8")))
        row["attempted"] = True
    path = out_dir / "result.json"
    if not path.exists():
        row.update(status=row.get("terminal", "missing"), success=None,
                   category="infrastructure_error" if row.get("attempted") else "pending")
        return row
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(result, dict) or result.get("task") != task or result.get("seed") != seed:
            raise ValueError("result identity does not match the planned cell")
        if not isinstance(result.get("environment_success"), bool):
            raise ValueError("environment_success must be a boolean")
    except (ValueError, OSError) as exc:
        row.update(status="invalid_result", success=None, category="infrastructure_error", attempted=True,
                   result_error=str(exc))
        return row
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
        attempted=True,
    )
    if row["success"]:
        row["category"] = "success"
    elif row["status"] in ("boot_error", "planner_error") or generation.get("status") == "error":
        row["category"] = "infrastructure_error"
    elif row["status"] == "timeout":
        row["category"] = "timeout"
    else:
        row["category"] = "policy_failure"
    outcome = result.get("outcome") or {}
    if outcome:
        row["outcome"] = {k: outcome.get(k) for k in ("goal_dist", "step", "holding", "lost") if k in outcome}
    return row


def _summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    judged = [r for r in rows if r.get("success") is not None]
    hits = sum(1 for r in judged if r["success"])
    tokens = [r["total_tokens"] for r in rows if r.get("total_tokens")]
    return {
        "expected": len(rows),
        "episodes": len(rows),
        "completed": len(judged),
        "attempted": sum(bool(r.get("attempted")) for r in rows),
        "pending": sum(r.get("category") == "pending" for r in rows),
        "missing_results": sum(r.get("success") is None for r in rows),
        "infrastructure_errors": sum(r.get("category") == "infrastructure_error" for r in rows),
        "timeouts": sum(r.get("category") == "timeout" for r in rows),
        "policy_failures": sum(r.get("category") == "policy_failure" for r in rows),
        "complete": bool(rows) and all(r.get("success") is not None and
                                        r.get("category") != "infrastructure_error" for r in rows),
        "completion_rate": round(len(judged) / len(rows), 4) if rows else 0.0,
        "judged": len(judged),
        # The headline denominator is the frozen plan, including missing/error cells.
        "native_sr": round(hits / len(rows), 4) if rows else None,
        "observed_sr": round(hits / len(judged), 4) if judged else None,
        "successes": hits,
        "total_tokens": sum(tokens) if tokens else None,
        "mean_tokens": round(sum(tokens) / len(tokens)) if tokens else None,
    }


def _planned_rows(manifest: dict[str, Any], out_dir: Path) -> list[dict[str, Any]]:
    tag = manifest["config"]["tag"]
    return [_row(cell["task"], cell["seed"],
                 out_dir / f"{cell['task']}_s{cell['seed']}{tag}",
                 out_dir / f"{cell['task']}_s{cell['seed']}{tag}.log")
            for cell in manifest["cells"]]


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


def _write_summary(rows: list[dict[str, Any]], out_dir: Path, *, planned: bool = True) -> dict[str, Any]:
    summary = _summarise(rows)
    summary["planned_denominator"] = planned
    if not planned:
        summary["complete"] = None
        summary["expected"] = None
    payload = {"summary": summary, "episodes": rows}
    _atomic_json(out_dir / "summary.json", payload)

    lines = [
        "# 标准 agent loop 跑局汇总",
        "",
        f"计划 {summary['expected']} 局，已获得有效结果 {summary['completed']} 局；成功 {summary['successes']} 局。",
        f"按全部计划 cell 计 SR = {summary['native_sr']}；完成率 = {summary['completion_rate']}。",
        f"缺失结果 {summary['missing_results']}，基础设施错误 {summary['infrastructure_errors']}，"
        f"超时 {summary['timeouts']}，策略失败 {summary['policy_failures']}。",
        "完整性：" + (str(summary["complete"]) if planned else "未知（历史目录没有冻结的计划清单）"),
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


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", nargs="+", choices=ALL_TASKS, default=None,
                        help="默认跑全部 10 个任务")
    parser.add_argument("--seeds", default="0", help="'0' / '0,3' / '0-2'")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "runs" / "play")
    parser.add_argument("--runtime", default="claude", choices=("claude", "codex", "openai"))
    parser.add_argument("--model", default=os.environ.get("ANTHROPIC_MODEL", "gpt-6-astra"))
    parser.add_argument("--arm", choices=("cells", "program"), default="cells")
    parser.add_argument("--feedback", choices=("rich", "pure"), default="rich")
    parser.add_argument("--images", choices=("on-motion", "on-demand", "none"), default="on-motion")
    parser.add_argument("--reasoning", default="xhigh")
    parser.add_argument("--primitives", choices=("full", "no-vla"), default="full")
    parser.add_argument("--max-programs", type=int, default=None)
    parser.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL") or os.environ.get("PYRUALEAN_BASE_URL"))
    parser.add_argument("--api-key-env", default=None, help="environment variable name only; never a key value")
    parser.add_argument("--openai-max-tokens", type=int, default=4096)
    parser.add_argument("--openai-nudges", type=int, default=2)
    parser.add_argument("--openai-timeout-s", type=float, default=float(os.environ.get("PYRUALEAN_OPENAI_TIMEOUT_S", "900")))
    parser.add_argument("--openai-extra-body", default=os.environ.get("PYRUALEAN_OPENAI_EXTRA_BODY", "{}"))
    parser.add_argument("--openai-tool-choice", choices=("auto", "required"), default="auto")
    parser.add_argument("--openai-temperature", type=float, default=None)
    parser.add_argument("--budget-s", type=float, default=600.0)
    parser.add_argument("--bimanual-budget-s", type=float, default=None,
                        help="override the time ceiling for NeedleRegrasp and BiPegTransfer")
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
    return parser


def _validate_args(args: argparse.Namespace) -> None:
    if isinstance(args.openai_extra_body, str):
        args.openai_extra_body = json.loads(args.openai_extra_body)
    if not isinstance(args.openai_extra_body, dict):
        raise ValueError("--openai-extra-body must be a JSON object")
    if set(args.openai_extra_body) & {"model", "messages", "tools", "tool_choice", "max_tokens", "temperature"}:
        raise ValueError("extra-body cannot override the model, tools, messages or explicit CLI sampling options")
    blocked_fields = {"api_key", "authorization", "password", "access_token", "secret"}
    def check_secret_fields(obj: Any) -> None:
        if isinstance(obj, dict):
            if any(str(key).lower() in blocked_fields for key in obj):
                raise ValueError("credentials belong in environment variables, not --openai-extra-body")
            for value in obj.values():
                check_secret_fields(value)
        elif isinstance(obj, list):
            for value in obj:
                check_secret_fields(value)
    check_secret_fields(args.openai_extra_body)
    if args.base_url:
        url = urlsplit(args.base_url)
        if url.username or url.password or url.query or url.fragment or url.scheme not in ("http", "https"):
            raise ValueError("base URL must be HTTP(S) without credentials, query or fragment")
    if args.runtime == "openai" and not args.base_url:
        raise ValueError("openai runtime requires --base-url or OPENAI_BASE_URL")
    if args.jobs < 1 or args.max_turns < 1 or args.budget_s <= 0:
        raise ValueError("jobs, max-turns and budget-s must be positive")
    budgets = [args.budget_s]
    if args.bimanual_budget_s is not None:
        if args.bimanual_budget_s <= 0:
            raise ValueError("bimanual-budget-s must be positive")
        budgets.append(args.bimanual_budget_s)
    if args.timeout_s <= max(budgets):
        raise ValueError("outer timeout-s must exceed every episode budget-s")
    if any(c in args.tag for c in ("/", "\\")) or args.tag in (".", ".."):
        raise ValueError("tag must be a directory suffix, not a path")
    if args.openai_nudges < 0 or args.openai_max_tokens < 0 or args.openai_timeout_s <= 0:
        raise ValueError("invalid openai response limits")


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)

    args.out = args.out.resolve()
    tasks = tuple(args.tasks) if args.tasks else ALL_TASKS
    if args.summary_only:
        with _suite_lock(args.out):
            manifest_path = args.out / "manifest.json"
            if manifest_path.exists():
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                rows = _planned_rows(manifest, args.out)
                summary = _write_summary(rows, args.out)
            else:
                summary = _write_summary(_scan_rows(args.out), args.out, planned=False)
        print(json.dumps(summary, ensure_ascii=False))
        return 0
    try:
        _validate_args(args)
        seeds = _parse_seeds(args.seeds)
        if len(set(tasks)) != len(tasks):
            raise ValueError("tasks must be unique")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    args.out.mkdir(parents=True, exist_ok=True)
    with _suite_lock(args.out):
        try:
            manifest = _prepare_manifest(args, tasks, seeds)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        args.manifest_sha256 = manifest["manifest_sha256"]
        return _execute_suite(args, manifest, tasks, seeds)


def _execute_suite(args: argparse.Namespace, manifest: dict[str, Any],
                   tasks: tuple[str, ...], seeds: list[int]) -> int:

    rows: list[dict[str, Any]] = []
    if not args.summary_only:
        _write_summary(_planned_rows(manifest, args.out), args.out)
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
                    _write_summary(_planned_rows(manifest, args.out), args.out)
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
                _write_summary(_planned_rows(manifest, args.out), args.out)
                print(
                    f"   status={row.get('status')} success={row.get('success')} "
                    f"turns={row.get('tool_turns')} steps={row.get('env_steps')} "
                    f"attempts={row.get('planner_attempts')}",
                    flush=True,
                )
    summary = _write_summary(_planned_rows(manifest, args.out), args.out)
    print()
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if summary["native_sr"] == 1.0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
