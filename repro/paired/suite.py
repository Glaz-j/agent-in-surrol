"""Plan and run an immutable, interleaved cells/direct-tools pilot.

The default invocation only writes a plan. Real provider execution requires
``--run``; ``--fake`` runs the episode's fixed synthetic planner instead.
Every episode owns one process and one immutable attempt directory. A missing
execution record never proves that an earlier process has stopped.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

from . import CORRECTION_VERSION

TASKS = (
    "NeedleReach", "NeedlePick", "GauzeRetrieve", "PegTransfer",
    "NeedleRegrasp", "BiPegTransfer", "ECMReach", "MisOrient", "StaticTrack", "ActiveTrack",
)
INTERFACES = ("cells", "primitive_tools")
BIMANUAL = frozenset({"NeedleRegrasp", "BiPegTransfer"})
SCHEMA = "pyrua-surrol-paired-suite-v1"
VALID_NATIVE_STATUSES = frozenset({"completed", "timeout", "malformed"})


class CampaignError(RuntimeError):
    """A campaign cannot safely or comparably continue."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode("utf-8")).hexdigest()


def _read(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object: {path.name}")
    return value


def _write_new(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def _write_summary(path: Path, value: dict) -> None:
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    _write_new(temporary, value)
    os.replace(temporary, path)


@contextlib.contextmanager
def suite_lock(out: Path):
    """Exclusive kernel ownership across plan, execution and summary writes."""
    out.mkdir(parents=True, exist_ok=True)
    with (out / ".suite.lock").open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            if handle.tell() == 0:
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise CampaignError("another runner currently owns this suite") from exc
        else:
            import fcntl
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise CampaignError("another runner currently owns this suite") from exc
        try:
            yield
        finally:
            if os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def runtime_environment() -> dict:
    versions = {}
    for package in ("numpy", "scipy", "pybullet", "gym", "gymnasium", "httpx", "Pillow", "opencv-python"):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = None
    return {"python_executable": sys.executable, "python_version": platform.python_version(),
            "python_implementation": platform.python_implementation(), "platform": sys.platform,
            "machine": platform.machine(), "packages": versions}


def parse_seeds(text: str) -> list[int]:
    seeds: list[int] = []
    for token in text.split(","):
        token = token.strip()
        if "-" in token:
            start, end = (int(part) for part in token.split("-", 1))
            if start < 0 or end < start:
                raise ValueError("seed ranges must be nonnegative and increasing")
            seeds.extend(range(start, end + 1))
        else:
            seeds.append(int(token))
    if not seeds or any(seed < 0 for seed in seeds) or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be distinct nonnegative integers")
    return seeds


def make_plan(tasks: list[str], seeds: list[int], config: dict) -> list[dict]:
    if not tasks or len(set(tasks)) != len(tasks) or any(task not in TASKS for task in tasks):
        raise ValueError("tasks must be a nonempty, unique subset of supported tasks")
    if not seeds or len(set(seeds)) != len(seeds) or any(seed < 0 for seed in seeds):
        raise ValueError("seeds must be distinct nonnegative integers")
    plan = []
    for task in tasks:
        budget = config["bimanual_budget_s"] if task in BIMANUAL else config["budget_s"]
        for seed in seeds:
            for interface in INTERFACES:
                plan.append({
                    "cell_id": f"{task}_s{seed}_{interface}", "task": task, "seed": seed,
                    "interface": interface, "trajectory_seed": seed,
                    "max_episode_steps": 500 if task == "ActiveTrack" else 50,
                    "budget_s": budget, "outer_timeout_s": budget + config["outer_grace_s"],
                })
    return plan


def source_identity(repo: Path) -> dict:
    """Content identity, independent of result commits and generated artifacts."""
    repo = repo.resolve()
    roots = (
        repo / "repro/paired", repo / "repro/pyrualean_plugin",
        repo / "repro/code_as_action/knowledge",
        repo / "resources/external/PyRUA-Lean-main/src",
        repo / "resources/external/PyRUA-Lean-main/docs",
        repo / "resources/official_code/SurRoL/surrol",
    )
    files = set()
    for root in roots:
        if not root.is_dir():
            raise CampaignError(f"required source directory is missing: {root}")
        files.update(path for path in root.rglob("*")
                     if path.is_file() and path.suffix in (".py", ".md")
                     and "__pycache__" not in path.parts)
    assets = repo / "resources/official_code/SurRoL/surrol/assets"
    if not assets.is_dir():
        raise CampaignError(f"required simulation assets are missing: {assets}")
    files.update(path for path in assets.rglob("*") if path.is_file())
    for relative in (
        "repro/code_as_action/surrol_adapter.py", "repro/code_as_action/surrol_ecm_adapter.py",
        "repro/surrol_compat.py", "requirements-local-20261107.txt",
    ):
        path = repo / relative
        if not path.is_file():
            raise CampaignError(f"required source file is missing: {path}")
        files.add(path)
    entries = {path.relative_to(repo).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
               for path in sorted(files)}
    return {"sha256": _hash(entries), "files": entries}


def _git_head(root: Path) -> str | None:
    if not (root / ".git").exists():
        return None
    result = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                            capture_output=True, text=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def prepare_manifest(out: Path, repo: Path, config: dict, plan: list[dict],
                     sources: dict, *, resume: bool) -> dict:
    identity = {"config": config, "planned_cells": plan, "sources": sources}
    digest = _hash(identity)
    path = out / "manifest.json"
    if path.exists():
        if not resume:
            raise CampaignError("manifest already exists; use --resume to verify the frozen campaign")
        old = _read(path)
        if old.get("schema") != SCHEMA or old.get("identity_sha256") != _hash(old.get("identity")):
            raise CampaignError("manifest is invalid or its identity has been altered")
        if old["identity_sha256"] != digest:
            raise CampaignError("resume refused: configuration, planned cells, or source content changed")
        return old
    if out.exists() and any(path.name != ".suite.lock" for path in out.iterdir()):
        raise CampaignError("output directory is nonempty without a valid manifest")
    manifest = {"schema": SCHEMA, "created_at": _now(), "identity_sha256": digest,
                "identity": identity, "provenance": {
                    "repository_commit": _git_head(repo),
                    "pyrualean_commit": _git_head(repo / "resources/external/PyRUA-Lean-main"),
                    "surrol_commit": _git_head(repo / "resources/official_code/SurRoL"),
                    "python_executable": sys.executable, "python_version": sys.version,
                }}
    _write_new(path, manifest)
    return manifest


def _provider_audit(directory: Path, config: dict) -> dict:
    """Verify returned metadata; a route/model declaration is not engine proof."""
    if config["fake"]:
        return {"state": "not_applicable", "error": None}
    try:
        result = _read(directory / "result.json")
        generation, accounting = result["generation"], result["accounting"]
        responses = [json.loads(line) for line in
                     (directory / "runtime/responses.jsonl").read_text(encoding="utf-8").splitlines()]
        if not responses or any(not isinstance(row, dict) for row in responses):
            raise ValueError("missing provider response records")
        if responses != generation.get("response_models"):
            raise ValueError("provider response journal differs from generation")
        if [row.get("attempt") for row in responses] != list(range(1, len(responses) + 1)) \
                or len(responses) != accounting.get("http_attempts"):
            raise ValueError("provider HTTP attempt accounting differs from the journal")
        if any(type(row.get("valid_reply")) is not bool for row in responses):
            raise ValueError("provider response has an invalid reply marker")
        successful = [row for row in responses if row["valid_reply"]]
        if not successful or len(successful) != accounting.get("successful_model_replies"):
            raise ValueError("missing provider replies or reply accounting differs from the journal")
        for row in successful:
            if row.get("status_code") != 200 or row.get("response_model") != config["model"]:
                raise ValueError("valid provider reply has missing/changed model or non-200 status")
            usage = row.get("usage")
            if not isinstance(usage, dict):
                raise ValueError("missing provider usage report")
            prompt_details = usage.get("prompt_tokens_details") or {}
            completion_details = usage.get("completion_tokens_details") or {}
            if not isinstance(prompt_details, dict) or not isinstance(completion_details, dict):
                raise ValueError("invalid provider usage detail report")
            values = (usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0),
                      prompt_details.get("cached_tokens", 0), completion_details.get("reasoning_tokens", 0))
            if any(type(value) is not int or value < 0 for value in values):
                raise ValueError("invalid provider token values")
        return {"state": "verified", "error": None, "valid_replies": len(successful),
                "response_models": sorted({row["response_model"] for row in successful})}
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        return {"state": "failed", "error": str(exc)}


def _cell_record(out: Path, cell: dict, manifest: dict) -> dict:
    directory = out / cell["cell_id"]
    record = {**cell, "state": "planned", "terminal": False, "valid_result": False,
              "environment_success": None, "native_status": None, "error": None, "result": None,
              "provider_audit": {"state": "pending", "error": None}}
    if not directory.exists() or not any(directory.iterdir()):
        return record
    execution_path = directory / "execution.json"
    if not execution_path.exists():
        record.update(state="unknown_process", error="artifacts exist without a terminal execution record")
        return record
    try:
        execution = _read(execution_path)
        if execution.get("cell_id") != cell["cell_id"] or not isinstance(execution.get("exit_code"), int) \
                or not isinstance(execution.get("timed_out"), bool) \
                or execution.get("manifest_sha256") != manifest["identity_sha256"]:
            raise ValueError("invalid terminal execution record")
    except (OSError, ValueError, TypeError) as exc:
        record.update(state="unknown_process", error=str(exc))
        return record
    record["terminal"] = True
    record["provider_audit"] = _provider_audit(directory, manifest["identity"]["config"])
    if execution["timed_out"]:
        record.update(state="timeout", error="outer process deadline")
        return record
    if execution["exit_code"] != 0:
        record.update(state="infrastructure_failure", error=f"episode exit code {execution['exit_code']}")
        return record
    if record["provider_audit"]["state"] == "failed":
        record.update(state="infrastructure_failure",
                      error="provider audit failed: " + record["provider_audit"]["error"])
        return record
    try:
        result = _read(directory / "result.json")
        if (result.get("task"), result.get("seed"), result.get("interface")) != \
                (cell["task"], cell["seed"], cell["interface"]):
            raise ValueError("result identifies a different planned episode")
        if not isinstance(result.get("environment_success"), bool):
            raise ValueError("result has no boolean environment verdict")
        config = manifest["identity"]["config"]
        if result.get("fake") is not config["fake"]:
            raise ValueError("result fake/provider mode differs from the manifest")
        if not config["fake"] and result.get("model") != config["model"]:
            raise ValueError("result model differs from the manifest")
        if result.get("correction_version") != config["correction_version"] \
                or result.get("max_episode_steps") != cell["max_episode_steps"]:
            raise ValueError("result correction version or environment horizon differs from the manifest")
        if cell["task"] == "ActiveTrack" and result.get("trajectory_seed") != cell["trajectory_seed"]:
            raise ValueError("result trajectory seed differs from the manifest")
        protocol = result.get("protocol") or {}
        for key, expected in {
            "interface": cell["interface"], "model_reply_budget": config["model_reply_budget"],
            "budget_s": cell["budget_s"], "feedback": config["feedback"], "images": config["images"],
            "tool_choice": "required", "nudges": 0, "max_tokens": config["max_tokens"],
            "reasoning_effort": config["reasoning"], "interface_call_ceiling": None,
        }.items():
            if key not in protocol or protocol[key] != expected:
                raise ValueError(f"result protocol differs from manifest: {key}")
        replies = (result.get("accounting") or {}).get("successful_model_replies")
        attempts = (result.get("accounting") or {}).get("http_attempts")
        if type(replies) is not int or not 0 <= replies <= config["model_reply_budget"] \
                or type(attempts) is not int or attempts < replies:
            raise ValueError("invalid reply/HTTP-attempt accounting")
    except (OSError, ValueError, TypeError) as exc:
        record.update(state="infrastructure_failure", error=str(exc))
        return record
    record.update(result=result, environment_success=result["environment_success"], native_status=result.get("status"))
    generation_status = result.get("generation", {}).get("status")
    accounting_status = result.get("accounting", {}).get("generation_status")
    native_status = result.get("status")
    if not isinstance(native_status, str) or native_status not in VALID_NATIVE_STATUSES \
            or generation_status != native_status or accounting_status != native_status:
        record.update(state="infrastructure_failure", error="unrecognized or inconsistent terminal status")
    elif result.get("error"):
        record.update(state="infrastructure_failure", error=result["error"])
    elif native_status == "timeout":
        record.update(state="timeout", valid_result=True, error="episode runtime deadline")
    else:
        record.update(state="success" if result["environment_success"] else "policy_failure", valid_result=True)
    return record


def _pair_evidence(result: dict) -> dict:
    fields = ("initial_scene_sha256", "initial_observation_sha256", "trajectory_sha256",
              "common_context_sha256")
    evidence = {}
    for field in fields:
        value = result.get(field)
        if field == "trajectory_sha256" and result.get("task") != "ActiveTrack" and value is None:
            evidence[field] = None
        elif not isinstance(value, str) or len(value) != 64:
            raise ValueError(f"missing or malformed {field}")
        else:
            evidence[field] = value
    images = result.get("initial_images")
    if not isinstance(images, list):
        raise ValueError("missing initial_images list")
    normalized = []
    for item in images:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) \
                or not isinstance(item.get("sha256"), str) or len(item["sha256"]) != 64:
            raise ValueError("malformed initial image fingerprint")
        normalized.append((item["name"], item["sha256"]))
    if len({name for name, _ in normalized}) != len(normalized):
        raise ValueError("duplicate initial image names")
    evidence["initial_images"] = sorted(normalized)
    return evidence


def summarize(out: Path, manifest: dict) -> dict:
    plan = manifest["identity"]["planned_cells"]
    records = [_cell_record(out, cell, manifest) for cell in plan]
    by_key = {(row["task"], row["seed"], row["interface"]): row for row in records}
    pairs = []
    for cell in plan[::2]:
        left, right = [by_key[(cell["task"], cell["seed"], interface)] for interface in INTERFACES]
        pair = {"task": cell["task"], "seed": cell["seed"], "state": "pending", "differences": []}
        if left["terminal"] and right["terminal"]:
            try:
                if not left["valid_result"] or not right["valid_result"]:
                    raise ValueError("one or both episodes lack a valid scored result")
                first, second = _pair_evidence(left["result"]), _pair_evidence(right["result"])
                pair["differences"] = [key for key in first if first[key] != second[key]]
                pair["state"] = "pair_mismatch" if pair["differences"] else "verified"
            except (ValueError, TypeError) as exc:
                pair.update(state="incomplete_evidence", error=str(exc))
        pairs.append(pair)
    counts = {state: sum(row["state"] == state for row in records) for state in
              ("planned", "unknown_process", "success", "policy_failure", "timeout", "infrastructure_failure")}
    terminal = sum(row["terminal"] for row in records)
    successes = sum(row["valid_result"] and row["environment_success"] is True for row in records)
    complete = terminal == len(plan)
    qualified = complete and all(pair["state"] == "verified" for pair in pairs)
    summary = {"schema": SCHEMA, "updated_at": _now(),
               "experiment_kind": "fake_integration" if manifest["identity"]["config"]["fake"] else "provider_benchmark",
               "is_model_benchmark": not manifest["identity"]["config"]["fake"],
               "manifest_sha256": manifest["identity_sha256"],
               "planned_episodes": len(plan), "terminal_episodes": terminal,
               "valid_results": sum(row["valid_result"] for row in records),
               "provider_audit_failures": sum(row["provider_audit"]["state"] == "failed" for row in records),
               "counts": counts, "valid_environment_successes": successes,
               "observed_success_fraction_planned": successes / len(plan),
               "completion_status_counts": {status: sum(row["valid_result"] and row["native_status"] == status
                                                        for row in records) for status in sorted(VALID_NATIVE_STATUSES)},
               "complete": complete, "qualified_complete": qualified,
               "result_status": "complete_valid" if qualified else "complete_invalid" if complete else "partial",
               "planned_pairs": len(pairs), "verified_pairs": sum(p["state"] == "verified" for p in pairs),
               "pairs": pairs,
               "episodes": [{key: value for key, value in row.items() if key != "result"} for row in records],
               "notes": ["The denominator is the frozen planned episode count, including failures and missing cells.",
                         "Environment success is counted independently of terminal status: a valid runtime-timeout or malformed result may already have latched success.",
                         "Outer timeouts without a complete validated result provide no verified environment verdict.",
                         "A completed execution is never automatically rerun, including policy failures, timeouts and infrastructure failures.",
                         "Provider metadata/usage audit failures preserve the attempt and stop subsequent launches; a returned model field is a provider declaration, not independent engine verification.",
                         "Partial or mismatched pairs are not a qualified completed benchmark."]}
    _write_summary(out / "summary.json", summary)
    return summary


def episode_command(repo: Path, out: Path, config: dict, cell: dict) -> list[str]:
    command = [config.get("runtime_environment", {}).get("python_executable", sys.executable),
               "-m", "repro.paired.episode", "--task", cell["task"],
               "--seed", str(cell["seed"]), "--interface", cell["interface"],
               "--out", str(out / cell["cell_id"]), "--model", config["model"],
               "--model-reply-budget", str(config["model_reply_budget"]),
               "--budget-s", str(cell["budget_s"]), "--feedback", config["feedback"],
               "--images", config["images"], "--reasoning", config["reasoning"],
               "--max-tokens", str(config["max_tokens"]), "--base-url", config["base_url"],
               "--api-key-env", config["api_key_env"], "--correction-version", config["correction_version"],
               "--trajectory-seed", str(cell["trajectory_seed"])]
    if config["fake"]:
        command.append("--fake")
    return command


def execute_campaign(out: Path, repo: Path, manifest: dict, *, runner: Callable | None = None,
                     source_provider: Callable[[], dict] | None = None) -> dict:
    if runner is None:
        from .process_watchdog import run_process
        runner = run_process
    source_provider = source_provider or (lambda: source_identity(repo))
    config = manifest["identity"]["config"]
    summary = summarize(out, manifest)
    if summary["counts"]["unknown_process"]:
        raise CampaignError("unknown prior execution; no process termination or replacement is inferred")
    if summary["provider_audit_failures"]:
        raise CampaignError("provider metadata/usage audit failed; campaign cannot launch further episodes")
    for cell in manifest["identity"]["planned_cells"]:
        record = _cell_record(out, cell, manifest)
        if record["terminal"]:
            continue
        if record["state"] != "planned":
            raise CampaignError(f"cannot resume unresolved cell: {cell['cell_id']}")
        if source_provider() != manifest["identity"]["sources"]:
            raise CampaignError("source content changed after the manifest was frozen")
        directory = out / cell["cell_id"]
        command = episode_command(repo, out, config, cell)
        _write_new(directory / "process.json", {
            "schema": SCHEMA, "cell_id": cell["cell_id"], "manifest_sha256": manifest["identity_sha256"],
            "launch_intent_at": _now(), "runner_pid": os.getpid(), "child_pid": None,
            "child_pid_note": "The watchdog reports the actual child PID only in execution.json after reaping.",
            "command": command, "outer_timeout_s": cell["outer_timeout_s"],
        })
        try:
            execution = runner(command, cwd=repo, log_path=directory / "process.log",
                               timeout_s=cell["outer_timeout_s"], env=None)
        except BaseException:
            # No terminal record means unknown, even if the wrapper attempted cleanup.
            # Never guess from a missing PID that this episode may be restarted.
            summarize(out, manifest)
            raise
        _write_new(directory / "execution.json", {
            **execution, "schema": SCHEMA, "cell_id": cell["cell_id"],
            "manifest_sha256": manifest["identity_sha256"], "finished_at": _now(),
        })
        summary = summarize(out, manifest)
        if summary["provider_audit_failures"]:
            raise CampaignError("provider metadata/usage audit failed; subsequent episodes were not launched")
        if any(pair["state"] == "pair_mismatch" for pair in summary["pairs"]):
            raise CampaignError("pair fingerprint mismatch; subsequent episodes were not launched")
    return summarize(out, manifest)


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--out", type=Path, required=True)
    result.add_argument("--tasks", nargs="+", default=["all"])
    result.add_argument("--seeds", default="0")
    result.add_argument("--model", default="gpt-6-astra")
    result.add_argument("--model-reply-budget", type=int, choices=(40,), default=40)
    result.add_argument("--reasoning", choices=("high",), default="high")
    result.add_argument("--max-tokens", type=int, choices=(8192,), default=8192)
    result.add_argument("--feedback", choices=("pure",), default="pure")
    result.add_argument("--images", choices=("on-demand",), default="on-demand")
    result.add_argument("--budget-s", type=float, default=600)
    result.add_argument("--bimanual-budget-s", type=float, default=1200)
    result.add_argument("--outer-grace-s", type=float, default=60)
    result.add_argument("--base-url", default="http://127.0.0.1:18317/v1")
    result.add_argument("--api-key-env", default="OPENAI_API_KEY")
    result.add_argument("--correction-version", choices=(CORRECTION_VERSION,), default=CORRECTION_VERSION)
    result.add_argument("--resume", action="store_true")
    modes = result.add_mutually_exclusive_group()
    modes.add_argument("--plan-only", action="store_true")
    modes.add_argument("--fake", action="store_true")
    modes.add_argument("--run", action="store_true", help="explicitly launch real provider episodes")
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    repo = Path(__file__).resolve().parents[2]
    try:
        if any(not math.isfinite(value) or value <= 0 for value in
               (args.budget_s, args.bimanual_budget_s, args.outer_grace_s)):
            raise ValueError("episode budgets and outer grace must be finite and positive")
        if args.model_reply_budget < 1 or args.max_tokens < 1:
            raise ValueError("reply and output token budgets must be positive")
        endpoint = urlsplit(args.base_url)
        if endpoint.scheme not in ("http", "https") or not endpoint.hostname \
                or endpoint.username or endpoint.password or endpoint.query or endpoint.fragment:
            raise ValueError("base URL must be an HTTP endpoint without credentials, query, or fragment")
        tasks = list(TASKS) if args.tasks == ["all"] else args.tasks
        config = {key: getattr(args, key) for key in (
            "model", "model_reply_budget", "reasoning", "max_tokens", "feedback", "images",
            "budget_s", "bimanual_budget_s", "outer_grace_s", "base_url", "api_key_env", "correction_version",
        )}
        config.update(fake=args.fake, tool_choice="required", nudges=0, interface_call_ceiling=None,
                      scheduling="task_seed_interface_interleaved", jobs=1,
                      runtime_environment=runtime_environment())
        plan = make_plan(tasks, parse_seeds(args.seeds), config)
        out = args.out.resolve()
        with suite_lock(out):
            manifest = prepare_manifest(out, repo, config, plan, source_identity(repo), resume=args.resume)
            summary = (execute_campaign(out, repo, manifest) if args.run or args.fake
                       else summarize(out, manifest))
        print(json.dumps({key: summary[key] for key in (
            "experiment_kind", "planned_episodes", "terminal_episodes", "counts", "valid_environment_successes",
            "observed_success_fraction_planned", "complete", "qualified_complete", "result_status",
        )}, indent=2))
        return 0 if not (args.run or args.fake) or summary["qualified_complete"] else 2
    except (CampaignError, OSError, ValueError) as exc:
        print(f"paired suite: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
