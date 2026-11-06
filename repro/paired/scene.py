"""Host-only initial fingerprints; these diagnostics never enter policy context."""
from __future__ import annotations

import contextlib
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np


def jsonable(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="backslashreplace")
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    return value


def canonical_json(value: Any) -> str:
    return json.dumps(jsonable(value), sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode()).hexdigest()


@contextlib.contextmanager
def pinned_rng(trajectory_seed: int):
    """Redirect only seed(None) during host boot; restore the original function.

    SurRoL ActiveTrack otherwise gets OS entropy inside Trajectory. Explicit
    environment seeds retain their original meaning. No patch survives boot.
    """
    if trajectory_seed < 0:
        raise ValueError("trajectory_seed must be nonnegative")
    original = np.random.seed
    def seed(value=None):
        original(trajectory_seed if value is None else value)
    np.random.seed = seed
    try:
        yield
    finally:
        np.random.seed = original


def capture_initial_state(backend, *, task: str, seed: int, trajectory_seed: int,
                          images: dict[str, str], out_dir: Path) -> dict:
    """Persist exact observation, all body poses/joints, and full target path.

    This is an audit side channel owned by the host, outside the sandbox's
    workspace. It is never attached to the prompt, tools or model messages.
    """
    import pybullet as p
    if backend.env_steps() != 0:
        raise ValueError("initial fingerprint must be taken before any simulator action")
    bodies = []
    for index in range(p.getNumBodies()):
        body = p.getBodyUniqueId(index)
        bodies.append({"id": body, "info": p.getBodyInfo(body),
                       "pose": p.getBasePositionAndOrientation(body),
                       "velocity": p.getBaseVelocity(body),
                       "joints": [p.getJointState(body, j) for j in range(p.getNumJoints(body))]})
    constraints = [p.getConstraintInfo(p.getConstraintUniqueId(i))
                   for i in range(p.getNumConstraints())]
    scene = {"task": task, "seed": seed, "bodies": bodies, "constraints": constraints,
             "physics": p.getPhysicsEngineParameters()}
    observation = backend._obs
    trajectory = None
    if task == "ActiveTrack":
        traj = backend._inner.traj
        trajectory = {"trajectory_seed": trajectory_seed,
                      "seed_none_redirected": True,
                      "workspace_limits": traj.workspace_limits,
                      "xi": traj.xi, "yi": traj.yi, "pts": traj.pts,
                      "initial_index": traj._step,
                      "initial_env_index": backend._inner._step,
                      "scaling": backend._inner.SCALING}
    out_dir.mkdir(parents=True, exist_ok=False)
    for name, data in (("scene", scene), ("observation", observation), ("trajectory", trajectory)):
        (out_dir / f"{name}.json").write_text(canonical_json(data) + "\n", encoding="utf-8")
    return {"initial_scene_sha256": sha256(scene),
            "initial_observation_sha256": sha256(observation),
            "initial_images": [{"name": name, "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()}
                               for name, path in sorted(images.items())],
            "trajectory_seed": trajectory_seed if task == "ActiveTrack" else None,
            "trajectory_sha256": sha256(trajectory) if trajectory is not None else None}
