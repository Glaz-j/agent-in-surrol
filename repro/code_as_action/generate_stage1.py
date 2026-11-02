"""阶段 1 主实验：让 LLM 写 ``run(robo)`` 程序，在 SurRoL 上单发执行。

流程与 PyRUA-Lean 的评测口径一致——**单发（single-shot）**，模型写一次，
执行一次，中间没有 LLM。这样才能回答"code-as-action 能不能用"，而不是
"模型能不能在我反复提示下凑出一个解"。

每个单元::

    TaskCard → render_prompt → 模型 → 抽 ```python 块 → policy.py
             → 子进程 episode_host → result.json

用法::

    envs/surrol-py311/bin/python -m repro.code_as_action.generate_stage1 \
        --tasks NeedlePick GauzeRetrieve --seeds 0-5
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from pyrualean.prompt import TaskCard, render_prompt

from .surrol_adapter import SurrolRobot, register

TASKS = ("NeedleReach", "NeedlePick", "GauzeRetrieve")

#: 任务卡上给模型看的自然语言指令。SurRoL 的 ``task_language`` 在这些任务上
#: 是空的，所以这里用官方任务描述；它不是提示词泄漏，是任务的题面。
TASK_LANGUAGE = {
    "NeedleReach": "reach the target pose with the tool tip (no object to grasp)",
    "NeedlePick": "pick up the needle from the tray and bring it to the goal pose",
    "GauzeRetrieve": "pick up the gauze and bring it to the goal pose",
}

_FENCE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL)


def extract_python(text: str) -> str:
    """取回复中最长的 ```python 代码块。"""

    blocks = _FENCE.findall(text)
    if not blocks:
        raise ValueError("no fenced ```python block in the model response")
    return max(blocks, key=len).strip() + "\n"


def make_client() -> Any:
    """构造模型客户端。

    平台的网关用 ``auth_token`` 而不是 ``x-api-key``，并且要求带上
    ``ANTHROPIC_CUSTOM_HEADERS`` 里的路由头。
    """

    import anthropic

    headers: dict[str, str] = {}
    for line in os.environ.get("ANTHROPIC_CUSTOM_HEADERS", "").replace(";", "\n").splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip()] = value.strip()
    token = os.environ.get("ANTHROPIC_AUTH_TOKEN") or os.environ["ANTHROPIC_API_KEY"]
    return anthropic.Anthropic(
        auth_token=token,
        base_url=os.environ.get("ANTHROPIC_BASE_URL"),
        default_headers=headers or None,
    )


def call_model(client: Any, model: str, system: str, user: str, *, max_tokens: int = 8192) -> dict:
    """单次调用，返回文本与用量。"""

    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
        # 该模型默认会先输出很长的 thinking 块，8192 的预算会被思考全部吃掉、
        # 直接以 stop_reason=max_tokens 收尾且没有任何正文。关掉思考后同一
        # 个 prompt 只要 ~4k 输出 token 就能给出完整 policy。
        thinking={"type": "disabled"},
    )
    text = "".join(
        block.text for block in response.content if getattr(block, "type", "") == "text"
    )
    if not text.strip():
        raise RuntimeError(
            f"model returned no text (stop_reason={response.stop_reason}); "
            "the token budget was probably consumed by reasoning"
        )
    return {
        "text": text,
        "model": model,
        "stop_reason": response.stop_reason,
        "usage": {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
        },
    }


def build_card(task: str, seed: int, max_steps: int = 50) -> TaskCard:
    """任务卡。

    刻意**不放**任何初始坐标：程序必须在运行时从 ``robo.state()`` 读，
    否则"单发代码"可以被硬编码坐标蒙混过关，实验就不说明问题了。
    """

    return TaskCard(
        suite="stage1",
        task=task,
        seed=seed,
        task_language=TASK_LANGUAGE[task],
        object_names=[] if task == "NeedleReach" else ["tracked object"],
        max_env_steps=max_steps,
        robot="surrol",
        facts={
            "units": "every position in state() is in world units (metres x world_scale)",
            "where to look": "call robo.state() as the first line; it has tip_pos, "
            "grasp_point, desired_goal, world_scale and steps_left",
            "step budget": "each move_to iteration costs exactly 1 simulator step",
        },
    )


def run_cell(
    *,
    client: Any,
    model: str,
    task: str,
    seed: int,
    knowledge: str,
    out_root: Path,
    timeout_s: float,
    python: str,
) -> dict[str, Any]:
    """生成 + 执行一个单元。"""

    cell_dir = out_root / f"{task}_seed{seed}"
    cell_dir.mkdir(parents=True, exist_ok=True)

    card = build_card(task, seed)
    bundle = render_prompt(card, budget_s=int(timeout_s), knowledge=knowledge, robot_cls=SurrolRobot)
    (cell_dir / "prompt_system.txt").write_text(bundle.system, encoding="utf-8")
    (cell_dir / "prompt_user.txt").write_text(bundle.user, encoding="utf-8")

    record: dict[str, Any] = {"task": task, "seed": seed, "cell_dir": str(cell_dir)}
    started = time.perf_counter()
    try:
        reply = call_model(client, model, bundle.system, bundle.user)
    except Exception as exc:  # noqa: BLE001 - 记录失败单元，不中断整轮
        record["error"] = f"model call failed: {type(exc).__name__}: {exc}"
        record["success"] = False
        return record
    record["model"] = reply["model"]
    record["usage"] = reply["usage"]
    record["stop_reason"] = reply["stop_reason"]
    (cell_dir / "response.txt").write_text(reply["text"], encoding="utf-8")

    try:
        source = extract_python(reply["text"])
    except ValueError as exc:
        record["error"] = str(exc)
        record["success"] = False
        return record
    (cell_dir / "policy.py").write_text(source, encoding="utf-8")

    result_path = cell_dir / "result.json"
    log_path = cell_dir / "episode.log"
    proc = subprocess.run(
        [
            python, "-m", "repro.code_as_action.episode_host",
            "--policy", str(cell_dir / "policy.py"),
            "--task", task,
            "--seed", str(seed),
            "--timeout", str(timeout_s),
            "--out", str(result_path),
        ],
        capture_output=True,
        text=True,
        timeout=timeout_s + 120,
    )
    log_path.write_text(proc.stdout + ("\n--- stderr ---\n" + proc.stderr if proc.stderr else ""),
                        encoding="utf-8")

    if not result_path.is_file():
        record["error"] = f"episode host produced no result (exit {proc.returncode})"
        record["success"] = False
        record["host_stderr"] = proc.stderr[-2000:]
        return record

    result = json.loads(result_path.read_text(encoding="utf-8"))
    record.update(
        {
            "success": bool(result.get("success")),
            "steps": result.get("steps"),
            "outcome": result.get("outcome"),
            "sandbox_flags": result.get("sandbox_flags"),
            "policy_sha256": result.get("policy_sha256"),
            "final_state": result.get("final_state"),
            "error": result.get("error"),
            "stdout_tail": proc.stdout[-1500:],
        }
    )
    record["elapsed_s"] = round(time.perf_counter() - started, 1)
    return record


def _parse_seeds(text: str) -> list[int]:
    if "-" in text:
        lo, hi = text.split("-", 1)
        return list(range(int(lo), int(hi) + 1))
    return [int(part) for part in text.split(",") if part.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", nargs="+", default=list(TASKS), choices=TASKS)
    parser.add_argument("--seeds", default="0-5")
    parser.add_argument("--model", default=os.environ.get("STAGE1_MODEL") or os.environ.get("ANTHROPIC_MODEL"))
    parser.add_argument("--out", type=Path, default=Path("runs/stage1"))
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--knowledge", type=Path,
                        default=Path(__file__).resolve().with_name("knowledge") / "surrol.md")
    args = parser.parse_args(argv)

    register()
    knowledge = args.knowledge.read_text(encoding="utf-8")
    client = make_client()
    args.out.mkdir(parents=True, exist_ok=True)
    results_path = args.out / "results.jsonl"

    rows: list[dict[str, Any]] = []
    started = time.perf_counter()
    with results_path.open("a", encoding="utf-8") as sink:
        for task in args.tasks:
            for seed in _parse_seeds(args.seeds):
                row = run_cell(
                    client=client, model=args.model, task=task, seed=seed,
                    knowledge=knowledge, out_root=args.out,
                    timeout_s=args.timeout, python=args.python,
                )
                rows.append(row)
                sink.write(json.dumps(row, ensure_ascii=False) + "\n")
                sink.flush()
                state = row.get("final_state") or {}
                print(
                    f"{task:15s} seed={seed:<3d} success={str(row['success']):5s} "
                    f"steps={row.get('steps')} gd={state.get('goal_dist')} "
                    f"err={ (row.get('error') or '')[:70] }"
                )

    print()
    for task in args.tasks:
        group = [r for r in rows if r["task"] == task]
        hits = sum(bool(r["success"]) for r in group)
        print(f"{task:15s} {hits}/{len(group)}")
    print(f"total {time.perf_counter() - started:.0f}s  ->  {results_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())