"""Non-model, development-seed parity check for the ECM language-cache fix."""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "resources/external/PyRUA-Lean-main/src")]


def check(legacy_path, protocol, out):
    import repro.code_as_action
    from pyrualean.hosts import surrol_native as host
    from pyrualean.robots import get_adapter
    from repro.agent_evaluation.prompts import build_prompts
    from repro.agent_evaluation_panels.language import apply_instruction, ORIGINAL, REWRITES
    from repro.paired.scene import capture_initial_state, pinned_rng
    from repro.paired.suite import TASKS

    parent = json.loads(Path(protocol).read_bytes())
    legacy_path, out = Path(legacy_path), Path(out)
    legacy_sha = hashlib.sha256(legacy_path.read_bytes()).hexdigest()
    assert legacy_sha == parent["sources"]["campaign_and_panels"]["repro/agent_evaluation_panels/language.py"]
    spec = importlib.util.spec_from_file_location("parent_language", legacy_path)
    legacy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(legacy)
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for task in TASKS:
        for seed in (0, 1):
            for variant in (0, 1):
                directory = out / f"{task}_s{seed}_v{variant}"
                cell = host.Cell(task, seed=seed).with_budget()
                backend = None
                try:
                    with pinned_rng(seed) if task == "ActiveTrack" else contextlib.nullcontext():
                        backend, _ = host.boot(cell, directory)
                    before = host.dump_card(backend, cell, directory / "before")
                    fingerprint = capture_initial_state(backend, task=task, seed=seed,
                        trajectory_seed=seed, images=before.images, out_dir=directory / "before" / "state")
                    legacy_error = None
                    legacy_prompts = None
                    try:
                        legacy.apply_instruction(backend, variant)
                        card = host.dump_card(backend, cell, directory / "legacy")
                        normalized = copy.deepcopy(card)
                        normalized.images = {name: "same-initial-frame.png" for name in card.images}
                        legacy_prompts = build_prompts(normalized, get_adapter(cell.suite))[0]
                    except AttributeError as exc:
                        legacy_error = str(exc)
                    if task in TASKS[:6]:
                        assert legacy_error is None
                    else:
                        assert legacy_error is not None and "_envelopes" in legacy_error
                        assert backend._task_language == ORIGINAL[task]
                    # Restore only the language channel before the paired fixed call.
                    backend._task_language = ORIGINAL[task]
                    for envelope in getattr(backend, "_envelopes", ()):
                        if "task_language" in envelope:
                            envelope["task_language"] = ORIGINAL[task]
                    intervention = apply_instruction(backend, variant)
                    after = host.dump_card(backend, cell, directory / "after")
                    after_fingerprint = capture_initial_state(backend, task=task, seed=seed,
                        trajectory_seed=seed, images=after.images, out_dir=directory / "after" / "state")
                    assert fingerprint == after_fingerprint
                    assert backend.env_steps() == 0
                    assert after.task_language == REWRITES[task][variant]
                    before_facts = json.loads(before.to_json())
                    after_facts = json.loads(after.to_json())
                    for value in (before_facts, after_facts):
                        value.pop("images"); value.pop("task_language")
                    assert before_facts == after_facts
                    normalized = copy.deepcopy(after)
                    normalized.images = {name: "same-initial-frame.png" for name in after.images}
                    fixed_prompts = build_prompts(normalized, get_adapter(cell.suite))[0]
                    if legacy_prompts is not None:
                        assert legacy_prompts == fixed_prompts
                    rows.append({"task": task, "seed": seed, "variant": variant,
                        "legacy_error": legacy_error, "zero_environment_steps": True,
                        "state_observation_images_trajectory_unchanged": True,
                        "nonlanguage_card_fields_unchanged": True,
                        "all_five_psm_prompts_byte_identical": legacy_prompts is not None,
                        "intervention": intervention, "fingerprint": fingerprint,
                        "fixed_prompt_sha256": {k: hashlib.sha256(v.encode()).hexdigest()
                                                 for k, v in fixed_prompts.items()}})
                    print(json.dumps({"task": task, "seed": seed, "variant": variant, "passed": True}), flush=True)
                finally:
                    if backend is not None:
                        backend.close()
    result = {"schema": "surrol-language-cache-nonmodel-validation-v1",
        "parent_protocol_sha256": parent["sha256"], "legacy_source_sha256": legacy_sha,
        "fixed_source_sha256": hashlib.sha256((ROOT / "repro/agent_evaluation_panels/language.py").read_bytes()).hexdigest(),
        "validation_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "model_requests": 0, "development_seeds_only": [0, 1], "checks": len(rows),
        "legacy_psm_successes": sum(r["legacy_error"] is None for r in rows),
        "legacy_ecm_attribute_errors": sum(r["legacy_error"] is not None for r in rows),
        "all_checks_passed": len(rows) == 40, "rows": rows}
    (out / "summary.json").write_bytes((json.dumps(result, indent=2)+"\n").encode())
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy-language", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = check(args.legacy_language, args.protocol, args.out)
    print(json.dumps({k: result[k] for k in ("checks", "all_checks_passed", "model_requests")}))
