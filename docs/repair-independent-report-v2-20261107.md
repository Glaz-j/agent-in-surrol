# Partial repair reports: counts are not final success rates

The independent repair reporter now emits schema
`pyrua-surrol-repair-independent-report-v2`. Task and method success fractions
remain `null` until all 40 or 120 planned final cases, respectively, have valid
evidence. Observed success counts and verification coverage remain explicit.
Markdown displays partial counts as `N observed; M/D verified`, avoiding an
unexecuted final suite appearing as a zero success rate.

This changes reporting of incomplete evidence only. It does not modify the
running development-v3 campaign, its frozen evidence auditor, model prompts,
selection, acceptance rules or evaluator. Full-denominator results are unchanged.
The 18 independent-report tests pass, including missing-final evidence, unknown
cost, and unchanged completed-method rates. Archived v2 campaign reports remain
unchanged and are still reproduced with their original Git-archived reporter.

Every new report records its reporter and evidence-auditor source hashes. A
checkpoint must identify the committed raw evidence it covers; later in-flight
requests are not inferred from files absent from that checkpoint.
