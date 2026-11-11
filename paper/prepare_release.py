"""Bind the integrated manuscript to verified component evidence and final costs.

Run after numerical generation, PDF compilation, and visual review. This checks
existing artifacts only; it makes no model calls or simulator executions.
"""
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = ROOT / "results/efficiency-recovery-20261112"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


def check_map(base, mapping):
    for name, digest in mapping.items():
        need(sha(base / name) == digest, f"Evidence changed: {base / name}")


def main():
    audit_path = RESULTS / "confirmation-main-final-audit.json"
    comparison_path = RESULTS / "confirmation-main-paired-final.json"
    cost_path = RESULTS / "cost-inventory-confirmation-final.json"
    audit, comparison, cost = map(read, (audit_path, comparison_path, cost_path))
    need(audit["complete_artifacts"] and not audit["errors"] and not audit["missing"], "Incomplete final audit")
    need(audit["audited"] == len(audit["episodes"]) == 1584, "Final coverage")
    need(len(audit["infrastructure_faults"]) == 2 and audit["valid"] == 1582, "Retained service-fault disposition")
    need(comparison["complete"] and comparison["unique_episodes"] == 1584, "Complete comparison required")
    for item in comparison["inputs"]:
        need(sha(ROOT / item["path"]) == item["sha256"], "Comparison input changed")
    need(sha(ROOT / "scripts/compare_confirmation.py") == comparison["analysis_source_sha256"], "Analysis changed")
    need(cost["inventory_valid"] and cost["all_declared_cases_terminal"], "Final resource inventory required")
    physical = cost["physical_records"]
    need(len(physical) == len({r["result"] for r in physical}) == 3343, "Unique campaign records")
    confirmation = {r["result"]: r for r in physical if r["campaign"] == "confirmation-main-v1-20261112"}
    need(len(confirmation) == 1584, "Cost coverage")
    for row in audit["episodes"]:
        need(sha(ROOT / row["result_path"]) == row["result_sha256"] == confirmation[row["result_path"]]["sha256"], "Result/cost hash mismatch")

    earlier = read(HERE / "evidence.json")
    check_map(ROOT, earlier["sources"])
    development = read(HERE / "campaign/evidence.json")
    check_map(ROOT, development["sources"])
    for key in ("derived_tables", "figure_files"):
        check_map(HERE / "campaign", development[key])
    need(sha(HERE / "campaign/numbers.tex") == development["number_macros_sha256"], "Development numbers changed")
    need(sha(HERE / "prepare_campaign.py") == development["generator_sha256"], "Development generator changed")

    presentation = read(HERE / "confirmation/evidence.json")
    need(presentation["comparison_sha256"] == sha(comparison_path), "Presentation comparison mismatch")
    need(presentation["unique_episodes"] == 1584, "Presentation coverage")
    check_map(HERE / "confirmation", presentation["artifacts"])
    need(sha(HERE / "prepare_confirmation.py") == presentation["generator_sha256"], "Confirmation generator changed")
    cases = read(HERE / "confirmation/cases/evidence.json")
    need(cases["audit_complete_matrix"] and cases["audit_sha256"] == sha(audit_path), "Cases must bind the final audit")
    check_map(HERE / "confirmation/cases", cases["figures"])
    need(sha(HERE / "prepare_case_studies.py") == cases["generator_sha256"], "Case generator changed")

    sources = [HERE / p for p in ("main.tex", "numbers.tex", "discussion.tex", "reproducibility.tex", "research_appendices.tex", "references.bib", "iclr2027_conference.sty", "iclr2027_conference.bst")]
    sources += sorted((HERE / "campaign").glob("*.tex"))
    sources += sorted((HERE / "confirmation").glob("*.tex"))
    prose = "\n".join(p.read_text(encoding="utf-8") for p in sources if p.suffix == ".tex")
    need("_internal/" not in prose and "SYNTHETIC CONFIRMATION DATA" not in prose, "Internal fixture in manuscript")
    cited = {key.strip() for group in re.findall(r"\\cite\w*\{([^}]+)\}", prose) for key in group.split(",")}
    available = set(re.findall(r"@\w+\{([^,]+),", (HERE / "references.bib").read_text(encoding="utf-8")))
    need(cited <= available and len(cited) == 24, "Bibliography mismatch")
    need((HERE / "main.pdf").is_file(), "Build the manuscript first")

    evidence_paths = [HERE / p for p in ("evidence.json", "campaign/evidence.json", "confirmation/evidence.json", "confirmation/cases/evidence.json", "template-provenance.json")]
    evidence_paths += [audit_path, comparison_path, cost_path, RESULTS / "confirmation-main-report.md", RESULTS / "confirmation-main-final-failures.json"]
    report = {
        "schema": "pyrua-surrol-integrated-paper-release-v1",
        "release_date": "2026-11-12", "version": "preprint-4",
        "independent_freeze_commit": "4768a5624f31e3ddc2aecfabe01e70c7cc92a9fb",
        "final_evidence_commit_prefix": "f57add340",
        "generator_sha256": sha(Path(__file__)),
        "evidence": {p.relative_to(ROOT).as_posix(): sha(p) for p in evidence_paths},
        "manuscript_sources": {p.relative_to(ROOT).as_posix(): sha(p) for p in sources},
        "pdf": {"path": "paper/main.pdf", "sha256": sha(HERE / "main.pdf")},
        "checks": {"confirmation_attempts": 1584, "result_cost_hash_matches": 1584,
                   "campaign_physical_attempts": 3343, "source_construction_episodes_counted_separately": 30,
                   "retained_provider_faults": 2, "cited_references": len(cited)},
        "new_model_calls": 0, "new_simulator_runs": 0,
        "notes": ["Component manifests retain separate development, independent, illustrative-case, and earlier-study scopes.",
                  "This check binds an already compiled PDF; visual review remains a separate release requirement.",
                  "Known token totals retain missing request usage; cached/reasoning counts are subsets."]}
    (HERE / "research-evidence.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report["checks"]))


if __name__ == "__main__":
    main()
