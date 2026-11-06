"""Rebuild a disclosed Appendix-E-derived guide copy; never edit upstream files.

Python standard library only. No simulator, provider, or runtime is imported.
The upstream guide text is Apache-2.0, copyright the RPent Authors.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REVISION = "886b3b274d3dd30bbc15615ea512d65ae90bc8b3"
CONDITION = "libero-appendix-e-derived-v1"
SOURCE = {
    "strict_hybrid_guide.md": "c2984c3e02e04674178346ceff1b7047a8bf8d58ce4f0d244553f3304fe8c3e7",
    "pro_hybrid_guide.md": "48792bcf309716d638fdebbb03a93eb4a17e8320a19b8307cf58421e07025f5c",
    "env_calibration.md": "65152ed6e2096ee7403f991003b81536a977d836c1160db9e975009bbc938e1a",
}
BANNER = (
    "<!-- Derived Appendix-E cleanup (libero-appendix-e-derived-v1), not recovered "
    "original paper guide bytes. Source: RLinf/RPent at " + REVISION + "; Apache-2.0. -->\n\n"
)


def span(first, last, reason, *, remove=(), keep=()):
    return dict(first=first, last=last, reason=reason, remove=list(remove), keep=list(keep))


# All replacements are deletions from the exact source span. The provenance
# banner is the only addition; no robot instruction or success strategy is added.
EDITS = {
    "strict_hybrid_guide.md": [
        span(25, 25, "Remove audit-format label."),
        span(126, 142, "Remove memory retrieval instructions; retain existing general grasp and bowl-offset knowledge.", keep=[(137, 138), (141, 142)]),
        span(183, 184, "Remove audit-writing instruction while retaining failure verdict and no-teleport rule.", remove=["write an honest\n", " audit"]),
        span(207, 208, "Remove audit-writing clause; keep STOP and finish.", remove=[" and write the audit", "(success or an honest `terminated:false`), "]),
        span(319, 319, "Remove the bare external-memory identifier; retain the already stated bowl-offset formula.", remove=["`feedback_bowl_eef_y_offset` — "]),
        span(466, 467, "Remove external-memory reference; preserve the existing full-prompt grasp advice.", remove=[" See\n`feedback_pi0_pick_full_prompt.md` and the prompt-ladder note in MEMORY."]),
        span(521, 554, "Remove audit checklist, audit JSON and recipe-export workflow. The no-teleport rule and primitive vocabulary remain in their dedicated sections."),
        span(561, 562, "Remove external-memory attribution; preserve the existing visual-inspection heuristic.", remove=[" This is the lesson of\n  `feedback_failure_forensics.md` — applies even more strongly here."]),
        span(585, 585, "Remove audit regime requirement."),
        span(587, 603, "Remove seed-0 corpus, sibling-recipe retrieval and corpus-derived winning-pattern summary."),
    ],
    "pro_hybrid_guide.md": [
        span(18, 19, "Remove audit-format cross-reference; preserve guide/API link.", remove=[", and the `strict_perception`\n  audit format"]),
        span(40, 40, "Remove failure-audit instruction; retain recovery and finish.", remove=["write an honest failure audit and "]),
        span(54, 54, "Remove audit-format label."),
        span(193, 195, "Remove external-memory lookup for per-item altitudes; retain live frame check.", remove=[" (per-item\nOBJECT-frame altitudes are in\n`memory/libero/global/project_libero_object_pro_done.md`)"]),
        span(251, 252, "Remove external-memory citation; preserve fixture-localization explanation.", remove=[" See\n`memory/libero/global/feedback_swap_perturbs_fixtures.md`."]),
        span(342, 351, "Remove audit/recipe output paths and seed-0 reference corpus instruction."),
        span(376, 404, "Remove audit JSON schema and writing workflow."),
        span(420, 421, "Remove audit-writing clause; retain current-episode recovery and finish.", remove=["write an honest stuck/failure audit and\n  "]),
        span(439, 443, "Remove memory corpus from directory tree; preserve guide and setup-script entries."),
        span(446, 455, "Remove auto-memory and seed-0 recipe retrieval instructions."),
        span(459, 463, "Remove seed-0 recipe-based expansion instruction. Other non-memory research-agenda items are retained and flagged as ambiguous."),
        span(484, 484, "Remove quick-reference memory-read instruction."),
        span(498, 500, "Remove quick-reference audit/recipe-writing step."),
    ],
    "env_calibration.md": [
        span(33, 34, "Remove external-memory lookup; preserve scene-frame description.", remove=["; its per-item pick/place altitudes are in\n`memory/libero/global/project_libero_object_pro_done.md`"]),
        span(143, 144, "Remove external-memory citation; preserve the existing scripted-grasp limitation.", remove=[" — see\n   `memory/libero/global/feedback_scripted_pick_limits.md`"]),
    ],
}

AMBIGUITIES = [
    dict(file="strict_hybrid_guide.md", source_lines=[137, 141], decision="retain",
         reason="General oracle-free grasp explanation and 4.5-cm bowl offset were embedded in a memory section. Only retrieval instructions are removed; the existing operational knowledge is retained."),
    dict(file="strict_hybrid_guide.md", source_lines=[426, 452], decision="retain",
         reason="Generic within-episode bowl-to-plate procedure is called a recipe, but is not a seed-specific saved trajectory or instruction to read prior runs."),
    dict(file="strict_hybrid_guide.md", source_lines=[24, 24], decision="retain",
         reason="Legacy 1200-second budget text is not a memory/audit instruction; launch-contract mismatch needs a separate disclosed decision."),
    dict(file="strict_hybrid_guide.md", source_lines=[186, 198], decision="retain",
         reason="Automatic-image language is written for tool calling. Changing it for the code arm would be a distinct interface-specific edit."),
    dict(file="pro_hybrid_guide.md", source_lines=[53, 53], decision="retain",
         reason="Budget-increase advice is outside memory/recipe/audit deletion scope."),
    dict(file="pro_hybrid_guide.md", source_lines=[464, 474], decision="retain",
         reason="Cross-seed experiment agenda and generic re-localization advice do not themselves retrieve a seed-specific recipe; deleting this information requires an explicit broader prompt transformation."),
    dict(file="pro_hybrid_guide.md", source_lines=[421, 421], decision="retain",
         reason="The phrase 'document it' may mean ordinary episode-local explanation, rather than writing an audit file; ambiguous and not removed."),
    dict(file="pro_hybrid_guide.md", source_lines=[476, 497], decision="retain_except_explicit_memory_line",
         reason="Human setup commands include a different model and seed-0 launch example, plus one-tool-at-a-time wording; these are not a retrieved seed-0 recipe. They are not certified as an appropriate online policy instruction."),
    dict(file="env_calibration.md", source_lines=[24, 28], decision="retain",
         reason="Existing fixture/task-family calibration table is authored operating knowledge, not access to a cross-episode corpus."),
    dict(file="env_calibration.md", source_lines=[135, 144], decision="retain_except_external_memory_pointer",
         reason="Existing task-named empirical recovery guidance is not a saved seed-specific trajectory. Removing it would alter the operating knowledge beyond the explicit cleanup."),
]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def derive(name: str, raw: bytes):
    if name not in SOURCE or sha(raw) != SOURCE[name]:
        raise ValueError("source file hash differs: " + name)
    # Keep source line endings and characters exactly. UTF-8 decoding is only
    # needed for the human-readable edit manifest.
    lines = raw.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    cursor, chunks, records = 0, [], []
    for index, edit in enumerate(EDITS[name]):
        first, last = edit["first"], edit["last"]
        start, end = offsets[first - 1], offsets[last]
        if start < cursor:
            raise ValueError("overlapping source edit")
        original = raw[start:end]
        if edit["keep"]:
            replacement = b"".join(b"".join(lines[a - 1:b]) for a, b in edit["keep"])
            if any(a < first or b > last or a > b for a, b in edit["keep"]):
                raise ValueError("retained lines outside source span")
        elif edit["remove"]:
            replacement = original
            for fragment in edit["remove"]:
                target = fragment.encode()
                if replacement.count(target) != 1:
                    raise ValueError(f"non-unique/missing deletion in {name}:{first}: {fragment!r}")
                replacement = replacement.replace(target, b"", 1)
        else:
            replacement = b""
        # A replacement must be a byte subsequence of its original span.
        iterator = iter(original)
        if not all(any(x == byte for x in iterator) for byte in replacement):
            raise ValueError("edit introduces bytes beyond provenance banner")
        chunks.extend((raw[cursor:start], replacement))
        cursor = end
        records.append(dict(edit_id=f"{name}:{index + 1:02d}", source_first_line=first,
            source_last_line=last, source_start_byte=start, source_end_byte=end,
            reason=edit["reason"], original_text=original.decode(), retained_text=replacement.decode(),
            original_span_sha256=sha(original), retained_span_sha256=sha(replacement),
            bytes_removed=len(original)-len(replacement)))
    chunks.append(raw[cursor:])
    derived = BANNER.encode() + b"".join(chunks)
    return derived, dict(source_raw_sha256=sha(raw), source_bytes=len(raw),
        derived_raw_sha256=sha(derived), derived_bytes=len(derived), edits=records)


def build(source_dir: Path):
    outputs, files = {}, {}
    for name in SOURCE:
        outputs[name], files[name] = derive(name, (source_dir / name).read_bytes())
    manifest = dict(schema="pyrua-libero-derived-guides-v1", condition=CONDITION,
        recovered_original_paper_bytes=False, source_repository="https://github.com/RLinf/RPent",
        source_revision=REVISION, source_subdirectory="robots/libero/guides",
        license="Apache-2.0", transform_sha256=sha(Path(__file__).read_bytes()),
        provenance_banner=BANNER, only_non_deletion_addition="provenance_banner",
        files=files, unresolved_retained_items=AMBIGUITIES,
        model_api_calls=0, simulator_calls=0)
    return outputs, manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=ROOT)
    parser.add_argument("--write", action="store_true", help="write a fresh derived directory/manifest; never overwrite")
    parser.add_argument("--check", action="store_true", help="verify checked-in bytes and manifest without writing")
    args = parser.parse_args(argv)
    if args.write and args.check:
        parser.error("choose --write or --check")
    outputs, manifest = build(args.source_dir)
    if args.write:
        target = args.output_root / "derived"
        manifest_path = args.output_root / "manifest.json"
        if target.exists() or manifest_path.exists():
            raise FileExistsError("derived directory or manifest already exists")
        target.mkdir(parents=True)
        for name, raw in outputs.items():
            with (target / name).open("xb") as stream:
                stream.write(raw)
        with manifest_path.open("xb") as stream:
            stream.write(canonical(manifest))
    if args.check:
        for name, expected in outputs.items():
            if (args.output_root / "derived" / name).read_bytes() != expected:
                raise ValueError("derived file differs: " + name)
        if (args.output_root / "manifest.json").read_bytes() != canonical(manifest):
            raise ValueError("manifest differs")
    print(json.dumps({"condition": CONDITION, "recovered_original_paper_bytes": False,
        "mode": "write" if args.write else "check" if args.check else "validate_sources_only",
        "files": {name: details["derived_raw_sha256"] for name, details in manifest["files"].items()}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
