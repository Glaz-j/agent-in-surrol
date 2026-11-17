"""B1 context pairing must preserve state while undoing registered wording."""
import hashlib
import json
import unittest

from repro.agent_evaluation_panels.language import ORIGINAL, REWRITES
from scripts.audit_agent_evaluation_campaign import normalize_rewrite_context


def context(instruction, value=0.25):
    return ("# Shared task scoring\nNative success only.\n"
            f"- task instruction (authoritative): {instruction!r}\n"
            + json.dumps({"task_language": instruction, "position": value}) + "\n")


class ContextNormalizationTests(unittest.TestCase):
    def test_all_registered_wordings_restore_the_original_context(self):
        for task, original in ORIGINAL.items():
            for rewritten in REWRITES[task]:
                with self.subTest(task=task, rewritten=rewritten):
                    self.assertEqual(normalize_rewrite_context(
                        context(rewritten), original, rewritten), context(original))

    def test_apostrophe_changes_repr_quotes_and_defeats_raw_replacement(self):
        original, rewritten = ORIGINAL["MisOrient"], REWRITES["MisOrient"][1]
        raw = context(rewritten)
        self.assertNotEqual(raw.replace(rewritten, original), context(original))
        self.assertEqual(normalize_rewrite_context(raw, original, rewritten),
                         context(original))

    def test_state_and_scoring_changes_still_break_pairing(self):
        original, rewritten = ORIGINAL["MisOrient"], REWRITES["MisOrient"][1]
        baseline = hashlib.sha256(context(original).encode()).hexdigest()
        for changed in (context(rewritten, value=0.26),
                        context(rewritten).replace("Native success only.", "Changed scoring.")):
            normalized = normalize_rewrite_context(changed, original, rewritten)
            self.assertNotEqual(hashlib.sha256(normalized.encode()).hexdigest(), baseline)

    def test_missing_changed_or_duplicate_authoritative_lines_are_rejected(self):
        original, rewritten = ORIGINAL["MisOrient"], REWRITES["MisOrient"][1]
        raw = context(rewritten)
        line = f"- task instruction (authoritative): {rewritten!r}\n"
        for changed in (raw.replace(line, ""), raw.replace(line, line + line),
                        raw.replace(line, "- task instruction (authoritative): 'different'\n")):
            with self.assertRaisesRegex(ValueError, "authoritative instruction line differs"):
                normalize_rewrite_context(changed, original, rewritten)


if __name__ == "__main__":
    unittest.main()
