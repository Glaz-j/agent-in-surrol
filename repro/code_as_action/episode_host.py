"""在一个独立子进程里执行一份生成策略，只针对一个 SurRoL 单元。

为什么要子进程：PyBullet 的多数 API 默认 ``physicsClientId=0``，一个进程里
同时只应有一个活动环境；而模型写的程序可能死循环、可能吞掉异常、也可能真的
把物理引擎弄坏。每个 episode 一个进程，父进程只读一个 JSON 结果，坏掉的
单元不会污染后面的单元。

用法::

    envs/surrol-py311/bin/python -m repro.code_as_action.episode_host \
        --policy runs/stage1/NeedlePick_seed0/policy.py \
        --task NeedlePick --seed 0 \
        --out runs/stage1/NeedlePick_seed0/result.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from dataclasses import asdict
from pathlib import Path
from typing import Any

from pyrualean.runner import PolicyLoadError, load_policy, run_policy
from pyrualean.sandbox import audit_source, blocked_names, make_builtins

from .surrol_adapter import SurrolBackend, SurrolRobot


def run_one(
    policy_path: Path,
    *,
    task: str,
    seed: int,
    max_steps: int | None,
    timeout_s: float,
) -> dict[str, Any]:
    """跑一个单元，返回可直接 JSON 序列化的结果字典。"""

    record: dict[str, Any] = {
        "task": task,
        "seed": seed,
        "policy": str(policy_path),
        "policy_sha256": None,
        "sandbox_flags": [],
        "blocked_names": [],
        "outcome": None,
        "success": False,
        "steps": None,
        "final_state": None,
        "ledger": None,
        "error": None,
    }

    source = policy_path.read_text(encoding="utf-8")
    import hashlib

    record["policy_sha256"] = hashlib.sha256(source.encode("utf-8")).hexdigest()
    record["sandbox_flags"] = audit_source(source, workspace=policy_path.parent)
    record["blocked_names"] = blocked_names(source)
    if record["blocked_names"]:
        record["error"] = (
            "policy names introspection routes the sandbox refuses: "
            + ", ".join(record["blocked_names"])
        )
        return record

    backend = SurrolBackend(task, seed=seed, max_episode_steps=max_steps)
    started = time.perf_counter()
    try:
        robo = SurrolRobot(backend)
        try:
            policy = load_policy(policy_path, builtins=make_builtins(policy_path.parent))
        except PolicyLoadError as exc:
            record["outcome"] = {
                "status": "load_error",
                "error_type": type(exc).__name__,
                "error_message": str(exc),
            }
            record["error"] = str(exc)
            record["final_state"] = asdict(robo.state())
            record["steps"] = robo.state().step
            return record

        outcome = run_policy(policy, robo, timeout_s=timeout_s)
        record["outcome"] = outcome.to_dict()
        state = robo.state()
        record["success"] = bool(state.success or backend.solved())
        record["steps"] = int(state.step)
        record["final_state"] = asdict(state)
        record["ledger"] = {
            "calls": [r.to_dict() for r in robo._ledger],
            "stateful_calls": robo._ledger.stateful_calls(),
            "env_steps": robo._ledger.env_steps(),
        }
        return record
    except BaseException as exc:  # noqa: BLE001 - 一定要落盘，父进程才知道发生了什么
        record["error"] = f"{type(exc).__name__}: {exc}"
        record["error_traceback"] = traceback.format_exc()
        return record
    finally:
        record["elapsed_s"] = round(time.perf_counter() - started, 2)
        backend.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--task", required=True)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--max-steps", type=int, default=None)
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)

    record = run_one(
        args.policy,
        task=args.task,
        seed=args.seed,
        max_steps=args.max_steps,
        timeout_s=args.timeout,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    # 退出码只表达"这个单元的结果能不能解析"，成败由 result.json 里的 success 表达。
    return 0 if record["outcome"] is not None else 1


if __name__ == "__main__":
    sys.exit(main())