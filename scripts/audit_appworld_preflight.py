"""Verify the encrypted no-model preflight archive without rerunning any world."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

from preflight_appworld import check_step, require, write_json


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_environment_io(path):
    text = path.read_text()
    pattern = r"\n### Environment Interaction (\d+)\n-+\n```python\n(.*?)\n```\n\n```\n(.*?)\n```\n\n"
    matches = list(re.finditer(pattern, text, re.DOTALL))
    require("".join(match.group(0) for match in matches) == text, "Unparsed environment log")
    require([int(match.group(1)) for match in matches] == list(range(1, len(matches) + 1)),
            "Environment interaction sequence differs")
    return [(match.group(2), match.group(3)) for match in matches]


def audit(publication, extracted):
    manifest = json.loads((publication / "manifest.json").read_bytes())
    require(sha(publication / "evidence.bundle") == manifest["bundle_sha256"], "Bundle changed")
    actual = {str(p.relative_to(extracted)): sha(p) for p in extracted.rglob("*") if p.is_file()}
    require(actual == manifest["files"], "Extracted archive is incomplete or changed")
    checks = 0
    for version in (1, 2):
        folder = extracted / f"evidence-v{version}"
        summary = json.loads((folder / "summary.json").read_bytes())
        fixture = json.loads((folder / "fixture.json").read_bytes())
        execution = json.loads((folder / "execution.json").read_bytes())
        scores = json.loads((folder / "external-scores.json").read_bytes())
        require(summary["model_calls"] == 0 and summary["passed"], "Unexpected preflight scope")
        require(sha(folder / "fixture.json") == summary["fixture_sha256"], "Fixture changed")
        require(sha(extracted / f"setup-evidence/preflight-source-v{version}.py") ==
                summary["source_sha256"], "Source receipt differs")
        for name, checksum in summary["private_evidence_sha256"].items():
            path = (folder / name).resolve()
            require(path.is_relative_to(folder.resolve()) and sha(path) == checksum,
                    "Private evidence seal differs")
        require(len(execution) == len(fixture["worlds"]) == len(scores) == 2, "Missing worlds")
        public_checks = []
        for row, spec, score in zip(execution, fixture["worlds"], scores):
            require(row["name"] == spec["name"] == score["name"], "World identity differs")
            require(row["ground_truth_loaded"] is False, "Ground truth was loaded for execution")
            require(row["execution_finished_before_scoring"], "Scoring was not separated")
            require(len(row["steps"]) == len(spec["steps"]), "Missing steps")
            official_log = (extracted / "experiments/outputs" / row["experiment_name"] /
                            "tasks" / row["task_id"] / "logs/environment_io.md")
            expected_io = [(step["code"], step["output"].rstrip()) for step in row["steps"]]
            require(read_environment_io(official_log) == expected_io,
                    "Journal does not match AppWorld's own execution log")
            for recorded, planned in zip(row["steps"], spec["steps"]):
                require(recorded["code"] == planned["code"] and
                        recorded["name"] == planned["name"] and
                        recorded["expected"] == planned["expected"], "Step identity differs")
                passed = check_step(recorded, planned["expected"])
                require(passed and recorded["passed"], "Interface check did not pass")
                public_checks.append({"world": row["name"], "name": recorded["name"], "passed": True})
                checks += 1
                if version == 2:
                    require(0 <= recorded["seconds"] < 60, "Invalid corrected elapsed time")
            require(score["task_success"] == spec["expected_external_success"] is False,
                    "Negative scoring control did not fail")
            require(score["num_tests"] > 0 and score["fail_count"] > 0, "Empty external score")
            if version == 2:
                require(0 < row["load_seconds"] < 600, "Invalid corrected load time")
                require(0.02 <= row["host_clock_probe_seconds"] < 10, "Clock probe failed")
        require(public_checks == summary["checks"], "Public checks do not match raw evidence")
        require(execution[0]["public_context_sha256"] == execution[1]["public_context_sha256"],
                "Initial public context differs")
    require((publication / "summary.json").read_bytes() ==
            (extracted / "evidence-v2/summary.json").read_bytes(), "Published summary differs")
    require((publication / "requirements.lock.txt").read_bytes() ==
            (extracted / "evidence-v2/requirements.lock.txt").read_bytes(), "Dependency lock differs")
    source = Path(__file__).with_name("preflight_appworld.py")
    require(sha(source) == summary["source_sha256"], "Current preflight source differs")
    logs = list((extracted / "experiments/outputs").glob("*/tasks/*/logs/environment_io.md"))
    evaluation_reports = list((extracted / "experiments/outputs").glob("*/tasks/*/evaluation/report.md"))
    attempts = manifest["attempts"]
    require(len(logs) == attempts["discovery_worlds"] + attempts["preflight_worlds"] == 6,
            "World initialization count differs")
    require(sum(len(read_environment_io(path)) for path in logs) ==
            attempts["discovery_execute_calls"] + attempts["preflight_execute_calls"] == 32,
            "Total execution count differs")
    require(len(evaluation_reports) == attempts["external_evaluations"] == 4,
            "External evaluation count differs")
    return {
        "schema": "appworld-no-model-interface-audit-v1", "passed": True,
        "sealed_files": len(actual), "interface_checks_recomputed": checks,
        "official_environment_logs_matched": 4,
        "world_initializations": len(logs), "handwritten_execute_calls": 32,
        "archived_external_evaluations": len(evaluation_reports),
        "valid_timing_version": 2, "v1_timing_excluded": True,
        "model_calls": 0, "new_world_executions": 0, "new_external_evaluations": 0,
        "manifest_sha256": sha(publication / "manifest.json"),
        "bundle_sha256": manifest["bundle_sha256"],
        "source_sha256": sha(Path(__file__)),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publication", required=True, type=Path)
    parser.add_argument("--extract-to", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    publication, extracted = args.publication.resolve(), args.extract_to.resolve()
    repo = Path(__file__).resolve().parents[1]
    require(not extracted.is_relative_to(repo), "Raw evidence must stay outside Git")
    require(not extracted.exists(), "Refusing to overwrite extracted evidence")
    manifest = json.loads((publication / "manifest.json").read_bytes())
    require(sha(publication / "evidence.bundle") == manifest["bundle_sha256"], "Bundle changed")
    from appworld.common.constants import PASSWORD, SALT
    from appworld.common.utils import unpack_bundle
    extracted.mkdir(parents=True)
    unpack_bundle(str(publication / "evidence.bundle"), str(extracted), PASSWORD, SALT)
    result = audit(publication, extracted)
    write_json(args.output, result)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
