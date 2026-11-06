"""SurRoL host for PyRUA-Lean: one episode of one task in this process.

PyRUA-Lean drives every robot through a *host module* with ten public symbols
(``Cell``, ``add_cell_args``, ``add_boot_args``, ``cell_from_args``,
``boot_options``, ``boot``, ``dump_card``, ``run_episode``, ``card_only``,
``main``).  ``pyrualean.play`` uses them to boot a simulator, render the task
card, run a policy and write ``result.json``; this module implements them for
SurRoL.

Differences from the RPent-backed hosts
---------------------------------------
* There is no RPent here: no env server, no VLA, no SAM3.  ``boot`` builds a
  ``SurrolBackend`` (PSM tasks) or an ``EcmBackend`` (ECM tasks) in this
  process and returns it as the "toolkit"; ``make_backend`` hands it back
  unchanged because both classes already implement the
  ``execute_tool``/``solved``/``artifact``/``env_steps``/``cancel`` protocol.
* PyBullet keeps one simulation per process (most calls default to
  ``physicsClientId=0``), so one episode per process, exactly like the RPent
  hosts.
* ``artifact`` exists only on the ECM tracking tasks; ``dump_card`` therefore
  tries it and simply attaches no image for the other eight tasks.

Two robots, one host
--------------------
``pyrualean.surrol`` (PSM, six tasks) and ``pyrualean.surrol_ecm`` (ECM, four
tasks) share this host: the cell's task decides which backend is built.  The
``Cell.suite`` therefore follows the task, which is what ``play.py`` records
in ``result.json`` and what ``evaluation/compare.py`` groups by.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import shutil
import signal
import sys
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from .._backend import Ledger
from ..prompt import TaskCard, render_prompt
from ..runner import PolicyLoadError, load_policy, policy_sha256, run_policy
from ..sandbox import DESCRIPTION as SANDBOX_DESCRIPTION
from ..sandbox import audit_source, make_builtins
from .common import RESULT_SCHEMA, stop_all
from .._surrol_prompt import adapt_image_note

try:  # installed copy: the package records where this repository lives
    from .._surrol_repo import REPO_ROOT
except ImportError:  # pragma: no cover - un-installed checkout
    REPO_ROOT = None
if REPO_ROOT and REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from repro.code_as_action.surrol_adapter import SUPPORTED_TASKS as PSM_TASKS  # noqa: E402
from repro.code_as_action.surrol_adapter import SurrolBackend, SurrolRobot  # noqa: E402
from repro.code_as_action.surrol_ecm_adapter import ENDOSCOPE_IMAGE  # noqa: E402
from repro.code_as_action.surrol_ecm_adapter import SUPPORTED_TASKS as ECM_TASKS  # noqa: E402
from repro.code_as_action.surrol_ecm_adapter import EcmBackend, EcmRobot  # noqa: E402

#: Every task this host can run, in the order the paper's table lists them.
TASKS: tuple[str, ...] = PSM_TASKS + ECM_TASKS

#: What each task's scene contains.  Names come from the URDFs the official
#: task scripts load (``surrol/tasks/*.py``), not from a guess.
TASK_OBJECTS: dict[str, list[str]] = {
    "NeedleReach": ["needle"],
    "NeedlePick": ["needle", "tray pad"],
    "GauzeRetrieve": ["gauze", "tray"],
    "PegTransfer": ["block", "peg board"],
    "NeedleRegrasp": ["needle"],
    "BiPegTransfer": ["block", "peg board"],
    "StaticTrack": ["target cube"],
    "ActiveTrack": ["target cube"],
}

#: One-line description of what "success" means on each task, shown on the card.
TASK_SUCCESS: dict[str, str] = {
    "NeedleReach": "the tool tip reaches the goal point (error < 5 mm)",
    "NeedlePick": "the needle is lifted to the goal point",
    "GauzeRetrieve": "the gauze is lifted out of the tray to the goal point",
    "PegTransfer": "the block is on the target peg",
    "NeedleRegrasp": "the needle is handed over and lies at the goal pose",
    "BiPegTransfer": "both blocks are on their target pegs",
    "ECMReach": "the endoscope tip reaches the goal point",
    "MisOrient": "the endoscopic view is no longer rotated (|misorientation| < 0.01 rad)",
    "StaticTrack": "the target's image centroid is within 0.01 NDC (1.28 px) of the centre",
    "ActiveTrack": "the target stays in view for the full 500-step budget",
}


def _max_steps(task: str) -> int:
    """The task's own step budget (the official ``max_episode_steps``)."""
    from repro.surrol_compat import MAX_STEPS

    return int(MAX_STEPS[task])


@dataclass(frozen=True)
class Cell:
    """One SurRoL evaluation cell: one task, one seed."""

    task: str
    seed: int = 0
    #: Requested step budget; ``None`` means "the task's own".  A request is
    #: clamped to the task's budget: the benchmark's protocol is a ceiling,
    #: not a suggestion (``play.py``'s own ``--max-episode-steps`` defaults to
    #: 10000 for the RPent hosts, and 10000 SurRoL steps would be a different
    #: benchmark).
    max_episode_steps: int | None = None
    cuda_device: int | None = None

    @property
    def suite(self) -> str:
        """``"surrol"`` (PSM) or ``"surrol_ecm"``: the adapter that runs this task."""
        return "surrol_ecm" if self.task in ECM_TASKS else "surrol"

    @property
    def tag(self) -> str:
        return f"{self.task}_s{self.seed}"

    @property
    def budget(self) -> int:
        """Effective simulator budget: the task's own, lowered by the caller at most."""
        native = _max_steps(self.task)
        if self.max_episode_steps is None:
            return native
        return max(1, min(int(self.max_episode_steps), native))

    def with_budget(self) -> Cell:
        """The same cell with ``max_episode_steps`` pinned to the effective budget."""
        return replace(self, max_episode_steps=self.budget)


def add_cell_args(parser: argparse.ArgumentParser) -> None:
    """SurRoL cell identifiers (``pyrualean play --robot surrol`` and this CLI).

    No ``--max-episode-steps`` here: ``pyrualean.play`` registers that option
    itself right after this call and passes what the user gave through
    :func:`cell_from_args`.
    """

    parser.add_argument("--task", required=True, choices=TASKS, help="SurRoL task name")
    parser.add_argument("--seed", type=int, default=0)


def add_boot_args(parser: argparse.ArgumentParser) -> None:
    """Boot options of :func:`boot`.

    Empty on purpose: the simulator is in this process, the assets come from
    the checkout, and there is no server to point at.  ``play.py`` still calls
    this, so it has to exist.
    """


def cell_from_args(args: argparse.Namespace) -> Cell:
    return Cell(
        task=str(args.task),
        seed=int(getattr(args, "seed", 0)),
        max_episode_steps=getattr(args, "max_episode_steps", None),
        cuda_device=getattr(args, "cuda_device", None),
    ).with_budget()


def boot_options(args: argparse.Namespace) -> dict[str, Any]:
    return {}


def _build_backend(task: str, *, seed: int, max_episode_steps: int) -> Any:
    if task in ECM_TASKS:
        return EcmBackend(task, seed=seed, max_episode_steps=max_episode_steps)
    if task in PSM_TASKS:
        return SurrolBackend(task, seed=seed, max_episode_steps=max_episode_steps)
    raise ValueError(f"unknown SurRoL task {task!r}; known: {TASKS}")


def boot(
    cell: Cell,
    out_dir: Path,
    *,
    rpent_root: str | None = None,  # accepted and ignored: no RPent here
    env_only: bool = False,  # accepted and ignored: the simulator is the environment
    **options: Any,
) -> tuple[Any, list[Any]]:
    """Build the SurRoL backend for ``cell`` and return ``(backend, [])``.

    The first element is called a *toolkit* by PyRUA-Lean; here it is the
    backend itself, which already speaks the backend protocol.  The list of
    daemons is empty — nothing runs outside this process.
    """

    if options:
        raise TypeError(f"surrol boot takes no options, got {sorted(options)}")
    del rpent_root, env_only
    out_dir.mkdir(parents=True, exist_ok=True)
    # The generic prompt promises LIBERO's two cameras; say what this robot has.
    adapt_image_note(tuple(getattr(robot_cls_for(cell.task), "CAMERAS", ())))
    backend = _build_backend(cell.task, seed=cell.seed, max_episode_steps=cell.budget)
    return backend, []


def make_backend(toolkit: Any) -> Any:
    """The host's backend *is* the boot result (``play.py`` calls this)."""
    return toolkit


def robot_cls_for(task: str) -> type:
    """The policy-facing robot class of ``task``."""
    return EcmRobot if task in ECM_TASKS else SurrolRobot# --------------------------------------------------------------------------- #
# Task card
# --------------------------------------------------------------------------- #


def _state_of(result: Any) -> tuple[dict[str, Any], str]:
    """Split a backend result into ``(state payload, task language)``.

    Our backends return the observation envelope directly; a host that
    returned a wrapper object with ``.result`` is handled the same way.
    """

    payload = getattr(result, "result", result)
    if not isinstance(payload, dict):
        return {}, ""
    language = str(payload.get("task_language") or "")
    state = payload.get("state")
    if isinstance(state, dict):
        return state, language
    return payload, language


def _vec(values: Any, digits: int = 4) -> str:
    return "[" + ", ".join(f"{float(v):.{digits}f}" for v in values) + "]"


def _world_scale(raw: dict[str, Any]) -> str:
    """One sentence about the unit system, singular when 1 m *is* one unit."""
    scale = float(raw.get("world_scale", 1.0))
    ratio = "1 world unit = 1 m" if scale == 1.0 else f"1 m = {scale:g} world units"
    return f"{ratio}; every position on this card is in world units"


def _psm_facts(task: str, raw: dict[str, Any]) -> dict[str, str]:
    arms = int(raw.get("n_arms", 1))
    facts: dict[str, str] = {
        "action space": (
            "10-D, one 5-D block per arm: [dx, dy, dz, rotation, jaw]"
            if arms > 1
            else "5-D: [dx, dy, dz, rotation, jaw]"
        ),
        "world scale": _world_scale(raw),
    }
    if arms > 1:
        facts["arms"] = f"{arms} PSMs (arm 0 = left, arm 1 = right); pass arm= to read or move one"
    for index in range(arms):
        prefix = f"arm {index} " if arms > 1 else ""
        # ``view_env_state`` was asked for arm 0; the facts below describe it.
        if index > 0:
            break
        facts[f"{prefix}tool tip position [x, y, z]"] = _vec(raw.get("tip_pos", (0.0, 0.0, 0.0)))
        facts[f"{prefix}tool tip euler [roll, pitch, yaw] rad"] = _vec(raw.get("tip_euler", (0.0, 0.0, 0.0)))
        opening = float(raw.get("jaw_opening", 0.0)) + 0.0
        facts[f"{prefix}jaw opening"] = f"{opening:.4f} rad (0 = closed, 0.698 = fully open)"
    if raw.get("object_pos"):
        facts["object position [x, y, z]"] = _vec(raw["object_pos"])
    if raw.get("object_yaw") is not None:
        facts["object yaw (rad)"] = f"{float(raw['object_yaw']):.4f}"
    if raw.get("grasp_point"):
        facts["grasp point (aim the tip here to grab)"] = _vec(raw["grasp_point"])
    if raw.get("place_point"):
        facts["place point (aim the tip here to release onto the goal)"] = _vec(raw["place_point"])
    facts["goal (desired_goal)"] = _vec(raw.get("desired_goal", (0.0, 0.0, 0.0)))
    facts["achieved_goal at step 0"] = _vec(raw.get("achieved_goal", (0.0, 0.0, 0.0)))
    facts["initial distance to goal"] = f"{float(raw.get('goal_dist', 0.0)):.5f} world units"
    facts["holding an object at step 0"] = str(bool(raw.get("holding", False)))
    facts["success means"] = TASK_SUCCESS.get(task, "")
    return facts


def _ecm_facts(task: str, raw: dict[str, Any]) -> dict[str, str]:
    mode = str(raw.get("mode", "move"))
    spaces = {
        "move": "3-D: [dx, dy, dz] endoscope-tip offsets in world units",
        "roll": "1-D: roll-joint velocity (1 action unit = 2.76 deg of roll)",
        "track": "3-D camera velocity [pan, tilt, dolly], each in [-1, 1]",
    }
    facts: dict[str, str] = {
        "action space": spaces.get(mode, mode),
        "world scale": _world_scale(raw),
        "endoscope tip position [x, y, z]": _vec(raw.get("eef_pos", (0.0, 0.0, 0.0))),
        "roll (deg)": f"{float(raw.get('roll_deg', 0.0)):.3f}",
    }
    if raw.get("misorientation") is not None:
        facts["misorientation (rad)"] = f"{float(raw['misorientation']):.5f}"
    if raw.get("target_ndc"):
        facts["target centroid (NDC, 1 unit = 128 px)"] = _vec(raw["target_ndc"], digits=5)
        facts["image error at step 0 (px)"] = f"{float(raw.get('image_err_px', 0.0)):.3f}"
        facts["target in view at step 0"] = str(bool(raw.get("in_view", False)))
    facts["goal (desired_goal)"] = _vec(raw.get("desired_goal", (0.0, 0.0, 0.0)), digits=5)
    facts["initial distance to goal"] = f"{float(raw.get('goal_dist', 0.0)):.5f}"
    facts["success means"] = TASK_SUCCESS.get(task, "")
    return facts


def dump_card(backend: Any, cell: Cell, out_dir: Path) -> TaskCard:
    """Write ``card.json`` (plus the step-0 endoscope frame) and return the card."""

    raw, language = _state_of(backend.execute_tool("view_env_state", {}))
    out_dir.mkdir(parents=True, exist_ok=True)
    card_dir = out_dir / "card"
    images: dict[str, str] = {}
    try:
        frame = backend.artifact(ENDOSCOPE_IMAGE, step=0)
    except Exception:  # noqa: BLE001 - only the ECM camera tasks record frames
        frame = b""
    if frame:
        card_dir.mkdir(parents=True, exist_ok=True)
        target = card_dir / ENDOSCOPE_IMAGE
        target.write_bytes(frame)
        images["endoscope"] = str(target)
    facts = _ecm_facts(cell.task, raw) if cell.task in ECM_TASKS else _psm_facts(cell.task, raw)
    card = TaskCard(
        suite=cell.suite,
        task=cell.task,
        seed=cell.seed,
        task_language=language,
        object_names=list(TASK_OBJECTS.get(cell.task, [])),
        images=images,
        max_env_steps=cell.budget,
        robot=cell.suite,
        facts=facts,
    )
    (out_dir / "card.json").write_text(card.to_json() + "\n", encoding="utf-8")
    return card# --------------------------------------------------------------------------- #
# Episode
# --------------------------------------------------------------------------- #


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _install_sigterm() -> None:
    def handler(signum: int, frame: Any) -> None:  # noqa: ARG001
        raise KeyboardInterrupt(f"signal {signum}")

    with contextlib.suppress(ValueError):  # not in the main thread
        signal.signal(signal.SIGTERM, handler)


def run_episode(
    policy_path: Path,
    cell: Cell,
    out_dir: Path,
    *,
    timeout_s: float = 1200.0,
    rpent_root: str | None = None,
) -> dict[str, Any]:
    """Run one policy file for one cell and write ``result.json``."""

    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    result: dict[str, Any] = {
        "schema": RESULT_SCHEMA,
        "system": "pyrualean",
        "backend": cell.suite,
        "suite": cell.suite,
        "task": cell.task,
        "seed": cell.seed,
        "task_language": None,
        "policy": {
            "path": str(policy_path),
            "sha256": policy_sha256(policy_path),
            "bytes": policy_path.stat().st_size,
        },
        "environment_success": False,
        "status": "boot_error",
        "reason": None,
        "error": None,
        "calls": 0,
        "stateful_calls": 0,
        "env_steps": 0,
        "env_steps_total": None,
        "policy_wall_s": None,
        "startup_s": None,
        "total_wall_s": None,
        "timeout_s": timeout_s,
        "max_episode_steps": cell.budget,
        "outcome": None,
        "prompt": None,
        "host": {
            "python": sys.executable,
            "cuda_device": cell.cuda_device,
            "simulator": "pybullet",
            "tasks": list(TASKS),
        },
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "notes": [],
    }
    shutil.copyfile(policy_path, out_dir / "policy.py")

    backend: Any = None
    ledger = Ledger()
    try:
        backend, daemons = boot(cell, out_dir, rpent_root=rpent_root)
        result["startup_s"] = time.perf_counter() - started
        card = dump_card(backend, cell, out_dir)
        result["task_language"] = card.task_language
        bundle = render_prompt(card, budget_s=int(timeout_s))
        prompt_text = bundle.text()
        (out_dir / "prompt.txt").write_text(prompt_text, encoding="utf-8")
        result["prompt"] = {
            "chars": len(prompt_text),
            "sha256": _sha256_text(prompt_text),
            "images": list(bundle.images),
        }

        robo = robot_cls_for(cell.task)(backend, ledger=ledger)
        _install_sigterm()
        scratch = out_dir / "workspace"
        scratch.mkdir(exist_ok=True)
        result["host"]["sandbox"] = SANDBOX_DESCRIPTION
        result["policy"]["sandbox_flags"] = audit_source(
            policy_path.read_text(encoding="utf-8", errors="replace"), workspace=scratch
        )
        try:
            policy = load_policy(policy_path, builtins=make_builtins(scratch))
        except PolicyLoadError as exc:
            result["status"] = "error"
            result["reason"] = "load"
            result["error"] = {"type": "PolicyLoadError", "message": str(exc)}
        else:
            with open(out_dir / "policy_output.txt", "w", encoding="utf-8") as handle:
                with contextlib.redirect_stdout(handle), contextlib.redirect_stderr(handle):
                    outcome = run_policy(policy, robo, timeout_s=timeout_s)
            result["status"] = outcome.status
            result["reason"] = outcome.reason
            result["policy_wall_s"] = outcome.elapsed_s
            if outcome.error_type:
                result["error"] = {
                    "type": outcome.error_type,
                    "message": outcome.error_message,
                    "traceback": outcome.traceback,
                }
        result["environment_success"] = bool(backend.solved())
        result["env_steps_total"] = backend.env_steps()
        final, _ = _state_of(backend.execute_tool("view_env_state", {}))
        result["outcome"] = {
            "success": bool(result["environment_success"]),
            "lost": bool(final.get("lost", False)),
            "goal_dist": final.get("goal_dist"),
            "step": final.get("step"),
            "holding": final.get("holding"),
        }
        if cell.task == "ActiveTrack" and result["environment_success"]:
            result["notes"].append(
                "ActiveTrack has no success event: an episode that survives the whole "
                "budget without losing the target is counted as a pass (same rule as "
                "the oracle baseline)"
            )
    except BaseException as exc:  # noqa: BLE001 - the result records boot failures
        result["error"] = {"type": type(exc).__name__, "message": str(exc)}
        if result["status"] == "boot_error":
            result["notes"].append("host failed before the policy started")
        else:
            result["status"] = "error"
        if isinstance(exc, KeyboardInterrupt):
            result["reason"] = "interrupted"
    finally:
        result["calls"] = len(ledger)
        result["stateful_calls"] = ledger.stateful_calls()
        result["env_steps"] = ledger.env_steps()
        ledger.write_jsonl(out_dir / "calls.jsonl")
        if backend is not None:
            with contextlib.suppress(Exception):
                backend.close()
        result["total_wall_s"] = time.perf_counter() - started
        (out_dir / "result.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    return result


def card_only(cell: Cell, out_dir: Path, *, rpent_root: str | None = None) -> TaskCard:
    """Boot the simulator, dump the task card and shut down."""

    backend, _daemons = boot(cell, out_dir, rpent_root=rpent_root)
    try:
        return dump_card(backend, cell, out_dir)
    finally:
        with contextlib.suppress(Exception):
            stop_all(backend, [])


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #


def _add_cell_args(parser: argparse.ArgumentParser) -> None:
    add_cell_args(parser)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--max-episode-steps", type=int, default=None)
    parser.add_argument("--rpent-root", default=None)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m pyrualean.hosts.surrol_native", description=__doc__
    )
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run one policy file for one cell")
    run.add_argument("--policy", type=Path, required=True)
    run.add_argument("--timeout-s", type=float, default=1200.0)
    _add_cell_args(run)
    card = sub.add_parser("card", help="dump the task card for one cell")
    _add_cell_args(card)
    args = parser.parse_args(argv)
    if args.command == "run":
        result = run_episode(
            args.policy.resolve(),
            cell_from_args(args),
            args.out.resolve(),
            timeout_s=args.timeout_s,
            rpent_root=args.rpent_root,
        )
        print(
            json.dumps(
                {
                    k: result[k]
                    for k in (
                        "status",
                        "reason",
                        "environment_success",
                        "calls",
                        "env_steps",
                        "policy_wall_s",
                    )
                },
                ensure_ascii=False,
            )
        )
        return 0 if result["status"] != "boot_error" else 2
    card_obj = card_only(cell_from_args(args), args.out.resolve(), rpent_root=args.rpent_root)
    print(card_obj.to_json())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())