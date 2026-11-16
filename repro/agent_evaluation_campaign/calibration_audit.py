"""Verify calibration receipts and recompute the chosen gain from physical traces."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import numpy as np

from repro.agent_evaluation.transport import encode
from repro.agent_evaluation_panels.attenuation import specification, transform
from repro.agent_evaluation_panels.calibrate import select


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(protocol_path, run):
    run = Path(run).absolute()
    plan = read(protocol_path)
    require(hashlib.sha256(encode({k: v for k, v in plan.items() if k != "sha256"})).hexdigest() == plan["sha256"],
            "calibration protocol digest")
    require(read(run / "protocol.json") == plan, "run calibration protocol differs")
    summary = read(run / "summary.json")
    require(summary["protocol_sha256"] == plan["sha256"] and summary["attempts"] == len(summary["rows"]) == len(plan["cases"]) == 60,
            "incomplete calibration")
    rows, parity = [], {}
    for case, listed in zip(plan["cases"], summary["rows"]):
        folder = run / case["id"]
        episode = folder / "episode"
        result = read(episode / "result.json")
        process = read(folder / "process.json")
        require(result == listed and result["case"] == read(episode / "attempt.json") == case, "calibration case differs")
        require(process["exit_code"] == 0 and not process["timed_out"] and result["status"] == "completed", "calibration host failure")
        require(result["model_requests"] == 0, "calibration called model")
        paths = {p.relative_to(episode).as_posix() for p in episode.rglob("*") if p.is_file() and p != episode / "result.json"}
        require(paths == set(result["evidence_sha256"]), "unsealed calibration files")
        for name, digest in result["evidence_sha256"].items():
            path = (episode / name).resolve()
            path.relative_to(episode.resolve())
            require(sha(path) == digest, "calibration evidence digest")
        states = read(episode / "final_state.json")
        success = lambda s: bool(s["success"] or (case["task"] == "ActiveTrack" and s["truncated"] and not s["lost"]))
        require(states and all(success(s) == result["success"] and s["step"] == result["env_steps"] for s in states), "calibration native verdict")
        scene = tuple(result[k] for k in ("initial_scene_sha256", "initial_observation_sha256", "trajectory_sha256", "initial_images"))
        require(parity.setdefault((case["task"], case["seed"]), scene) == scene, "calibration initial-state parity")
        spec = specification(case["task"], case["gain"])
        require(result["intervention"] == spec, "calibration intervention differs")
        actions = read(episode / "actions.json")
        require([a["step"] for a in actions] == list(range(result["env_steps"])), "missing calibration actions")
        changed = exposed = 0
        for action in actions:
            applied = transform(action["requested"], action["step"], spec)
            require(np.array_equal(applied, action["applied"]), "calibration did not apply registered transform")
            active = spec["start_step"] <= action["step"] < spec["stop_step_exclusive"] and case["gain"] != 1.
            was_changed = bool(np.any(applied != np.asarray(action["requested"])))
            require(active == action["window_active"] and was_changed == action["command_changed"], "calibration exposure differs")
            changed += was_changed
            exposed += active
        require(changed == result["changed_command_steps"] and exposed == result["window_exposed_steps"], "calibration exposure totals")
        rows.append({"case": case, "status": "completed", "success": result["success"],
                     "env_steps": result["env_steps"], "changed_command_steps": changed,
                     "window_exposed_steps": exposed, "result_sha256": sha(episode / "result.json")})
    selection = select(rows)
    require(selection == summary["selection"], "calibration selection differs")
    return {"schema": "evaluation-attenuation-calibration-audit-v1", "protocol_sha256": plan["sha256"],
            "summary_sha256": sha(run / "summary.json"), "auditor_sha256": sha(__file__), "executions": len(rows),
            "model_requests": 0, "initial_state_parity": True, "selection": selection, "rows": rows}
