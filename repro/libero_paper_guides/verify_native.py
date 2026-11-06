"""Offline guide-routing and static-prompt audit. Never boot an episode.

Requires the already installed native PyRUA Python dependencies. This imports
prompt/code interface definitions only, patches the episode launch boundary,
and calls the native guide copier into a fresh audit workspace.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
from unittest import mock

from build import ROOT, REVISION, SOURCE, build, canonical, sha

PYRUA_REVISION = "20dbb21e823030077ff4ddd4463cb91e36277515"
PATTERNS = {
    "external_memory_path_or_index": r"memory[/\\]libero|task_only/|MEMORY\.md|\{\{memory_dir\}\}",
    "explicit_memory_read": r"AUTO.MEMORY|READ (?:THE |EACH AVAILABLE LOCAL )?MEMORY|READ EACH AVAILABLE LOCAL MEMORY|read the auto.memory",
    "external_feedback_identifier": r"feedback_[A-Za-z0-9_]+(?:\.md)?|project_libero_object_pro_done\.md",
    "recipe_or_audit_word": r"\baudit\b|\brecipes?\b",
    "seed_reference": r"\bseed[- ]?0\b|seeds beyond 0|^- seed:",
    "other_model_or_launch": r"claude-opus|--planner|--max-turns|--planner-timeout-s|\*\*1200\*\*",
}


def scan(text):
    return {name: [dict(line=i, text=line) for i, line in enumerate(text.splitlines(), 1)
                   if re.search(pattern, line, re.IGNORECASE)] for name, pattern in PATTERNS.items()}


def revision(path):
    return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()


def literal_constant(path, name):
    """Read a source constant without importing a robot or memory manager."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        if any(isinstance(target, ast.Name) and target.id == name for target in targets):
            return ast.literal_eval(node.value)
    raise ValueError(f"literal constant not found: {path.name}:{name}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pyrua-root", type=Path, required=True)
    parser.add_argument("--rpent-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=ROOT / "validation")
    args = parser.parse_args(argv)
    pyrua, rpent = args.pyrua_root.resolve(), args.rpent_root.resolve()
    if revision(pyrua) != PYRUA_REVISION or revision(rpent) != REVISION:
        raise ValueError("native checkout revision differs")
    expected, manifest = build(rpent / "robots/libero/guides")
    if (ROOT / "manifest.json").read_bytes() != canonical(manifest):
        raise ValueError("derived manifest differs")
    for name, raw in expected.items():
        if (ROOT / "derived" / name).read_bytes() != raw:
            raise ValueError("derived bytes differ")
    if args.out.exists():
        raise FileExistsError("validation output already exists")
    args.out.mkdir(parents=True)
    sys.path[:0] = [str(pyrua / "src"), str(rpent)]
    import pyrualean.play as play
    from pyrualean.prompt import TaskCard
    from robots.libero.prompt_bundle import system_prompt, user_prompt
    from rpent.prompt.utils import format_prompt
    if not Path(play.__file__).resolve().is_relative_to(pyrua):
        raise ValueError("wrong PyRUA import")

    # Verify parser propagation without invoking play_episode/boot/model code.
    captured = {}
    def fake_episode(cell, out, **kwargs):
        captured.update(dict(guides=kwargs["guides"], guides_dir=kwargs["guides_dir"],
            images=kwargs["images"], feedback=kwargs["feedback"], robot=kwargs["robot"],
            runtime=kwargs["runtime"], reasoning=kwargs["reasoning_effort"], max_turns=kwargs["max_turns"],
            budget_s=kwargs["budget_s"], out=str(out), cell=repr(cell)))
        return {"status": "offline_mock_no_episode"}
    argv_probe = ["--robot", "libero", "--arm", "cells", "--suite", "libero_spatial_swap",
        "--task", "0", "--seed", "0", "--out", str(args.out / "never_launched"),
        "--guides", "--guides-dir", str(ROOT / "derived"), "--images", "on-demand",
        "--feedback", "pure", "--runtime", "codex", "--reasoning", "high",
        "--max-turns", "40", "--budget-s", "7200", "--codex-home", str(args.out / "unused-home")]
    with mock.patch.object(play, "play_episode", side_effect=fake_episode) as boundary, contextlib.redirect_stdout(io.StringIO()):
        rc = play.main(argv_probe)
    if rc != 0 or boundary.call_count != 1 or captured["guides"] is not True or captured["guides_dir"] != str(ROOT / "derived"):
        raise AssertionError("native CLI did not propagate explicit guide flags")
    copied = play.copy_guides(ROOT / "derived", args.out / "workspace/guides", names=())
    if copied != {name: sha(raw) for name, raw in expected.items()}:
        raise AssertionError("native copier changed guide bytes or file list")

    # Static surrogate card: no environment, observation, image or state was read.
    card = TaskCard(suite="libero_spatial_swap", task=0, seed=0,
        task_language="Pick the akita black bowl between the plate and the ramekin and place it on the plate",
        object_names=[], images={}, max_env_steps=10000)
    code_prompt = play.build_prompt("cells", card, budget_s=7200, max_programs=None,
        images="on-demand", feedback="pure", guides=True, budget_mode="calls", primitives="full")
    if "guides/" not in code_prompt:
        raise AssertionError("native guide note absent")
    surfaces = {"native_code_prompt.txt": code_prompt}
    # Raw baseline prompts are evidence of remaining blockers, not a new clean
    # baseline prompt. No policy/toolkit/environment object is constructed.
    variables = dict(suite="libero_spatial_swap", task=0, seed=0, mode="eval",
        memory_dir="UNAVAILABLE_MEMORY", output_dir="CURRENT_EPISODE_ONLY",
        recipe_tag="STATIC_CARD_ONLY", reference_tag="UNAVAILABLE_PRIOR_CASE")
    for profile in ("hf", "local"):
        values = dict(variables, memory_profile=profile)
        surfaces[f"rpent_{profile}_system_prompt_unmodified.txt"] = format_prompt(system_prompt(values), variables=values)
    surfaces["rpent_user_prompt_unmodified.txt"] = format_prompt(user_prompt(variables), variables=variables)
    # The robot catalogue includes exploration-only reset. It is not the whole
    # runtime catalogue: Toolkit separately registers shared IO/finish tools.
    # Read both literals and the documented memory-boundary suffix statically.
    # Preserve their descriptions, as Appendix E did, without a toolkit/robot.
    catalogue = literal_constant(rpent / "robots/libero/tools.py", "TOOLS_SPEC")
    common = literal_constant(rpent / "rpent/tools/common.py", "TOOLS_SPEC")
    boundary_note = literal_constant(rpent / "rpent/memory/tools.py", "MEMORY_BOUNDARY_NOTE")
    bound_common = [dict(spec) for spec in common]
    for spec in bound_common:
        if spec["name"] in {"read_text_file", "write_text_file", "list_dir"}:
            spec["description"] += boundary_note
    for name, value in (("rpent_robot_tools_source_unmodified.json", catalogue),
                        ("rpent_common_tools_source_unmodified.json", common),
                        ("rpent_common_tools_with_boundary_unmodified.json", bound_common)):
        surfaces[name] = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    source_fingerprints = {}
    for root, label, names in ((pyrua, "pyrua", ["src/pyrualean/play.py", "src/pyrualean/prompt.py"]),
                              (rpent, "rpent", ["robots/libero/prompt_bundle.py", "robots/libero/tools.py",
                                  "robots/libero/toolkit.py", "rpent/tools/common.py", "rpent/tools/toolkit.py",
                                  "rpent/memory/manager.py", "rpent/memory/tools.py", "rpent/prompt/utils.py"])):
        for name in names:
            source_fingerprints[f"{label}/{name}"] = sha((root / name).read_bytes())
    results = {}
    for name, text in surfaces.items():
        raw = text.encode()
        with (args.out / name).open("xb") as stream:
            stream.write(raw)
        results[name] = dict(sha256=sha(raw), bytes=len(raw), matches=scan(text))
    for name, raw in expected.items():
        results["guides/" + name] = dict(sha256=sha(raw), bytes=len(raw), matches=scan(raw.decode()))
    hard_keys = ("external_memory_path_or_index", "explicit_memory_read", "external_feedback_identifier")
    derived_hits = {name: {key: value for key, value in row["matches"].items() if key in hard_keys and value}
                    for name, row in results.items() if name.startswith("guides/") or name == "native_code_prompt.txt"}
    if any(derived_hits.values()):
        raise AssertionError("unresolved explicit memory retrieval in derived code surface")
    # Fail closed on a changed source and verify byte-for-byte rebuild determinism.
    from build import derive
    mismatch_rejected = False
    first = next(iter(SOURCE))
    try:
        derive(first, (rpent / "robots/libero/guides" / first).read_bytes() + b"\n")
    except ValueError:
        mismatch_rejected = True
    if not mismatch_rejected or build(rpent / "robots/libero/guides")[0] != expected:
        raise AssertionError("source identity/deterministic reconstruction failed")
    report = dict(schema="pyrua-libero-derived-guides-static-audit-v1", condition=manifest["condition"],
        recovered_original_paper_bytes=False, guide_manifest_sha256=sha((ROOT / "manifest.json").read_bytes()),
        verifier_sha256=sha(Path(__file__).read_bytes()), pyrua_revision=PYRUA_REVISION, rpent_revision=REVISION,
        cli_probe_argv=argv_probe, cli_probe_result=captured, episode_boundary_mocked=True,
        episode_launches=0, model_api_calls=0, simulator_calls=0, guide_copy_hashes=copied,
        static_surrogate_card=json.loads(card.to_json()), initial_scene_or_images_validated=False,
        native_code_static_prompt_and_all_guides_scanned=True,
        rp_relevant_source_sha256=source_fingerprints,
        source_tool_catalogues={"robot_count": len(catalogue), "common_count": len(common),
            "common_names": [spec["name"] for spec in common], "memory_boundary_suffix": boundary_note,
            "runtime_mcp_catalogue_instantiated": False},
        explicit_memory_retrieval_absent_from_derived_code_surface=True,
        deterministic_rebuild=True, changed_source_rejected=mismatch_rejected,
        surfaces=results, retained_ambiguities=manifest["unresolved_retained_items"],
        exact_paper_prompt_reproduction=False, ready_for_paper_benchmark=False,
        limitations=["Only static API/knowledge/contract/card and copied guides were inspected; no real initial observations or Codex request were generated.",
            "RPent system/user prompts are unmodified and still include memory/audit/seed-specific instructions; cleaning guides alone does not sanitize that interface.",
            "Robot and common tool catalogues are read from source literals, including the shared memory-boundary suffix. They are not an instantiated runtime toolkit: mode filters and driver bindings were not executed. Original tool descriptions remain unchanged as required by Appendix E.",
            "Retained human setup/budget/image/interface wording requires a separate explicit decision. No automatic removal or optimization was applied.",
            "A lexical scan is not a complete information-flow or filesystem-isolation proof."])
    with (args.out / "report.json").open("xb") as stream:
        stream.write(canonical(report))
    print(json.dumps({key: report[key] for key in ("condition", "episode_launches", "model_api_calls", "simulator_calls", "deterministic_rebuild", "changed_source_rejected", "ready_for_paper_benchmark")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
