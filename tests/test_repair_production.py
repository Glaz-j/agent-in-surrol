"""Production boundary checks with synthetic archives; no API or simulator."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from repro.repair import production as p


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value) + "\n").encode())


class ProductionBoundaries(unittest.TestCase):
    def test_public_feedback_must_match_independently_audited_bytes(self):
        row = {"valid": True, "environment_success": False, "native_status": "completed",
               "env_steps": 44, "finish_status": "success", "artifact_ref": "synthetic",
               "evidence_sha256": {"native_replay/messages.json": "a" * 64, "calls.jsonl": "b" * 64}}
        value = {"source_hashes": {"messages": "a" * 64, "calls": "b" * 64}}
        with patch.object(p.feedback, "load_public_feedback", return_value=value) as loader:
            self.assertEqual(p.feedback_loader(row, {}), value)
            self.assertEqual(loader.call_args.args[2]["finish_status"], "success")
            value["source_hashes"]["calls"] = "c" * 64
            with self.assertRaisesRegex(ValueError, "changed after independent audit"):
                p.feedback_loader(row, {})
        row["valid"] = False
        with self.assertRaisesRegex(ValueError, "independently audited"):
            p.feedback_loader(row, {})

    def test_confirmation_cannot_replace_attempts_or_relax_ledger_equality(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            cases, rows, planned, reports = [], {}, [], {}
            for i, (task, seed) in enumerate((("BiPegTransfer", 4), ("PegTransfer", 1), ("PegTransfer", 12))):
                original = root / f"original{i}"
                repeat = root / f"repeat{i}"
                cell = f"{task}_s{seed}"
                initial = {"scene": str(i)}
                write(original / "result.json", {"success": False})
                write(original / "calls.jsonl", {"tool": "move", "started_at": 1, "elapsed_s": 1, "steps": 4})
                write(repeat / cell / "calls.jsonl", {"tool": "move", "started_at": 90, "elapsed_s": 3, "steps": 4})
                case = {"case_id": p.case_id(task, seed), "task": task, "seed": seed,
                        "artifact_ref": str(original), "initial": initial}
                cases.append(case)
                rows[case["case_id"]] = {"environment_success": False}
                planned.append({"task": task, "seed": seed, "out": str(repeat), "manifest_sha256": str(i),
                                "original_episode": str(original),
                                "original_result_sha256": p.sha((original / "result.json").read_bytes())})
                reports[str(repeat)] = {"complete_valid": True, "valid_episodes": 1, "manifest_sha256": str(i),
                    "episodes": [{"task": task, "seed": seed, "success": False, "initial_evidence": initial,
                                  "cell_id": cell, "env_steps": 4}]}
            plan = root / "plan.json"
            write(plan, {"source_bundle_sha256": "b" * 64, "cells": planned})
            with patch.object(p, "CONFIRMATION", str(plan)), patch.object(p, "CONFIRMATION_SHA256", p.sha(plan.read_bytes())), \
                    patch.object(p, "audit_offline", side_effect=lambda path: copy.deepcopy(reports[str(path)])):
                checked = p.audit_confirmation({"bundle_sha256": "b" * 64}, cases, rows)
                self.assertEqual(checked["verified_cases"], 3)
                self.assertEqual(checked["additional_environment_steps"], 12)
                changed = Path(planned[0]["out"]) / "BiPegTransfer_s4" / "calls.jsonl"
                write(changed, {"tool": "move", "started_at": 90, "elapsed_s": 3, "steps": 5})
                with self.assertRaisesRegex(ValueError, "ledger did not reproduce"):
                    p.audit_confirmation({"bundle_sha256": "b" * 64}, cases, rows)
                cases[0]["artifact_ref"] = str(root / "replacement")
                with self.assertRaisesRegex(ValueError, "replaced original attempt"):
                    p.audit_confirmation({"bundle_sha256": "b" * 64}, cases, rows)

    def test_existing_plan_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            original = b"immutable original attempt"
            (out / "manifest.json").write_bytes(original)
            with self.assertRaisesRegex(ValueError, "overwrite"):
                p.freeze_plan(out, {}, b"bundle", b"protocol")
            self.assertEqual((out / "manifest.json").read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
