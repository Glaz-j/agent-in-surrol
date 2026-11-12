"""Validate one supplemental case, then invoke the unchanged episode function."""
import argparse
import json
from pathlib import Path
import repro.code_as_action
from repro.confirmation.episode import run
from .protocol import ROOT, STAGE, validate_manifest, sha
from repro.offline.bundle import write_new


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    manifest = validate_manifest(args.manifest)
    found = [c for c in manifest["cases"] if c["id"] == args.id]
    if len(found) != 1:
        p.error("case is outside the declared extension")
    case = found[0]
    if case["configuration"]["model_call_cap"] != 0:
        p.error("extension must not make model calls")
    args.task, args.seed, args.condition, args.policy = (case[k] for k in ("task", "seed", "condition", "policy"))
    args.bundle, args.stage = ROOT / case["bundle_path"], STAGE
    args.base_url = "http://127.0.0.1:18317/v1"
    result = run(args)
    write_new(args.out / "extension_receipt.json", {
        "manifest_path": args.manifest.resolve().relative_to(ROOT).as_posix(),
        "manifest_sha256": manifest["sha256"], "case_id": args.id,
        "result_sha256": sha(args.out / "result.json"),
        "extension_identity": manifest["extension_identity"]})
    print(json.dumps({k: result.get(k) for k in ("task", "seed", "success", "status", "error")}))
    return 0 if result["error"] is None and result["status"] == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
