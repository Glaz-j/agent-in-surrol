# Contact-tolerance control before claiming a new recovery mechanism

The audited hand-written regrasp comparator stops before closing when its
contact descent reports `reached=False`. The all-case motion diagnostic finds
that PegTransfer's failed contact ends about 0.249 mm from its target, whereas
BiPegTransfer's fault contains larger target drift and orientation error. This
motivates one explicit simple comparator, frozen before any refined candidate
native outcomes are observed.

Change only the regrasp body's contact-descent `tol` to 0.0005 world-scale units
(0.5 mm). Keep approach/return tolerance, speed, step caps, source motions,
monitor predicate, observation sites, 14-step local cap, two-invocation limit,
and 50-step horizon unchanged. An AST comparison verifies that reverting this
single keyword restores the entire original body. No alternative tolerance
values are searched and no model is called.

Execute both existing binding variants (none and fixed xy) on all three tasks
and both clean/fault conditions: 12 attempts. Keep normal cases, failures and
all costs. Compare each exact case with the published v2 regrasp comparator;
report native/API validity, final success, actual recovery steps, attachment,
and costs on common successes. Reaching within a relaxed tolerance is not task
success; only the unchanged simulator evaluator establishes completion.

This is a hand-written mechanism control, not an automatically discovered
algorithm. It does not alter the frozen generated-candidate expansion gate.
Any candidate qualifying under that gate must additionally be compared with
this stronger simple control before attributing gains to generated multi-step
code, learned applicability, or continuation-aware reasoning. A positive result
only on the exposed six-case cohort still requires new-source transfer.
