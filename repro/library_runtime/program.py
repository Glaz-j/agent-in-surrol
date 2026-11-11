"""Fixed helper bank and explicit deployment arms; no outcome-based retrieval."""
from pathlib import Path
from repro.offline.bundle import read
from repro.deployment.program import verify_source, parameterize
from repro.repair.candidate import validate_candidate
from repro.recovery.contract import helper_code

ROOT = Path(__file__).resolve().parents[2]
POLICIES = ("p0", "handwritten", "library_r0", "library_r1", "fresh")
TASKS = ("NeedlePick", "PegTransfer", "BiPegTransfer")


def configuration(task, policy):
    if task not in TASKS or policy not in POLICIES:
        raise ValueError("unknown library experiment task/arm")
    return {"method": policy, "blocks": "long" if policy == "p0" else "guarded",
            "factor": 1.0, "model_call_cap": 2 if policy == "fresh" else 0,
            "helper_step_cap": 6, "max_interventions": 2}


def bank_entry(task, policy):
    if policy not in ("library_r0", "library_r1"):
        return None
    slot = f"{task}_{policy}"
    audit = read(ROOT / "results/efficiency-recovery-20261112/recovery-generation-final-audit.json")
    if not audit["complete_valid"]:
        raise ValueError("complete helper generation audit required")
    row = next(r for r in audit["attempts"] if r["id"] == slot)
    path = ROOT / "runs/efficiency-recovery-generation-v1-20261112/attempts" / slot / "generation/candidate.json"
    candidate = validate_candidate(read(path))
    if not row["usable_helper"] or candidate["candidate_sha256"] != row["candidate_sha256"]:
        raise ValueError("audited helper changed")
    helper_code(candidate)
    return {"slot": slot, "path": path.relative_to(ROOT).as_posix(), "candidate": candidate}
