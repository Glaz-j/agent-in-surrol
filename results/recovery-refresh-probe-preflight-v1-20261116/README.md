# Paired physical-recovery interface passes native validation

All **18 native executions** pass the full audit. All six logged references
match the previously published unscheduled open-jaw-refresh/simple-recovery
baseline exactly in physical actions, semantic public-query traces, final
state, outcomes, steps, queries and initial scenes. All six skip/force pairs
match before intervention in physical actions, previous recovery decisions,
public features/budget and recorded full public observations/arm states.
All zero/nonzero displacement events are verified.

| Group | Success / 6 | Physical steps | Public state queries |
|---|---:|---:|---:|
| Logged fixed-baseline reference | 6 | 246 | 94 |
| Skip one selected recovery; retain later policy | 2 | 244 | 90 |
| Force the unchanged simple body at that site | 6 | 246 | 96 |

Site selection uses unreached moves first, then the earliest available index,
with remaining physical and invocation budget. It does not use final outcomes.
All six cases have an available selected site. Skipping consumes no recovery
invocation. Forcing invokes the exact fixed body and retains the same later
refresh/recovery policy.

The two NeedlePick probes execute four recovery steps each and the two
BiPegTransfer probes execute two steps each; these four pairs change from
failure under skip to success under force. Both PegTransfer probes execute
zero recovery steps and succeed in both conditions. The zero-step forced
calls still consume native recovery invocations and an additional observation;
they are not counted as new physical capabilities.

This validates the paired experimental interface. It does **not** demonstrate
newly generated code, learned applicability or held-out transfer: the forced
body is the existing simple rule, the three source programs and seed 1803 were
already exposed, and there are zero model calls. The previous 72-control
study's failed global prefix mechanism gate remains unchanged; this study
checks exact pairing relative to its complete fixed controller.

New cost: **18 attempts, 736 physical steps and 280 public state queries**;
no invalid executions, retries or horizon extensions. The prior 72-control
study, its eighteen-execution physical preflight and historical discovery are
additional costs, not free references.

The compiler now supports measuring an exact body's whole-continuation effect
above fixed refresh. A separate source-binding intervention interface has been
implemented and unit/compilation checked, but has no native validation or
generated-repair result yet. See the
[binding-interface scope](../../docs/recovery-memory-interface-v1.md).

Evidence: [complete audit](final-audit.json),
[frozen protocol](../../docs/recovery-refresh-probe-preflight-v1.md),
[raw executions](../../runs/recovery-refresh-probe-preflight-v1-20261116),
and [runner/auditor](../../scripts/run_recovery_refresh_probe_preflight.py).
