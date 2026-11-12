# Native group-structure and conditional-version learning

The current [V2 frozen factorial protocol](../runs/skill-group-factorial-v2-20261113/manifest.json)
uses real Astra proposals and native PyRUA Python execution. It is the next
learning experiment for scheme three, not a claim that the proposed method works.

V1 terminated at its bootstrap validation gate. Its [terminal audit](../results/skill-group-factorial-v1-20261113/terminal-audit.json)
accounts for twelve native original-program executions (8/12), one Astra request,
and 22,722 tokens. No proposed skill body executed. The returned two candidates
used a shared body for movement and gripper calls. The native checker explored
the gripper branch with a movement return type and rejected `jaws_blocked` on a
`Move`. This is a compiler compatibility failure, not a negative skill-learning
result. The response and rejected disposition remain immutable.

V2 adds method specialization: each wrapper uses the already known public API
method to specialize the guard/body and remove unreachable method branches.
The original native checker still validates every emitted program. The earlier
two candidates now pass all twelve native compilation combinations (four
versions × three parent programs). Four differential tests cover shared memory,
native return objects, guard exclusion, operand-valued short-circuit behavior
and helper parameter shadowing. No task name, scene seed or hidden simulator
state is used for specialization. V2 uses a fresh paid bootstrap request and
declares V1 costs as historical inputs; it does not relabel the rejected request.

The prerequisite [150-execution audit](../results/skill-groups-preflight-v1-20261113/final-audit.json)
passed: all ten tasks and three source programs preserve actions, final state,
completion and horizon under atomic, merged, observed and stateful identity
variants. Each arm completes 29/30. Original/atomic/merged use 128 queries;
observed/identity use 210. All arms use 2,136 physical steps. The identity version
actually executes and returns 127 times; it is only a callback/memory fixture.

The new study learns executable group versions, not exact-expression templates.
Within a group, a version can retain memory across original API calls. Splitting
and merging therefore changes the possible coordination and observation cost.
Competence is fitted from complete paired single-group interventions and weighted
by scene cluster. Unknown support falls back to the original native behavior.

## Frozen comparison

| Arm | Structure/body learning | Deployment selection |
|---|---|---|
| original | none | original code |
| seed_fixed | common initial Astra proposal | one fixed version |
| A | two rounds of structure and version proposals | one fixed version |
| B | unchanged common structure and versions | learned conditional routing |
| stack | selected A candidate | routing fitted only after A selection |
| joint | proposals receive actual routing outcomes and competence evidence | learned routing |
| atomic | own matched proposal search, one-statement boundaries fixed | learned routing |
| fixed | own matched proposal search, four-statement boundaries fixed | learned routing |

The common bootstrap takes the first of two submitted candidates before outcome
selection. The second is retained as unused evidence. Both structure controls
receive their own body search and physical competence samples; atomic initialization
is remeasured under atomic boundaries. A never receives learned-policy feedback.

Development uses three PSM source programs, two scenes and clean/strong conditions
(12 cases). Calibration uses two separate scenes (12 cases). Each of eight final
arms runs 220 cases: ten tasks × ten clean scenes, six manipulation tasks × ten
strong cases, and six × ten novel disturbance cases. Source programs also differ
between development and evaluation. ECM explicitly executes the original fallback;
it is not evidence of learned camera-skill transfer.

There are at most nine Astra requests and 4,136 enumerated physical executions
(hard ceiling 4,200). Rejected proposals and failed executions keep their costs;
there are no automatic retries. All deployment plans freeze before evaluation.
The evaluator remains independent of generated code. Calibration is an empirical
paired regression screen, not a safety guarantee.

Twenty-two focused tests cover execution semantics, support abstention, paired
prefixes, separation of A/joint feedback, post-selection stack fitting, stable
version identities and calibration regressions. Public feedback also verifies
the frozen development case, paid job, result digest and original source identity.

The current runner is [run_skill_group_factorial_v2.py](../scripts/run_skill_group_factorial_v2.py).
V1 source, protocol, execution and audit artifacts are retained unchanged.

The [V2 execution snapshot auditor](../scripts/audit_skill_group_v2_snapshot.py) checks
settled native/model attempts without rerunning physics. The separate
[full reconstruction auditor](../scripts/report_skill_group_factorial_v2.py) rebuilds
model views from development evidence, paired samples, fitted competence,
candidate selections, calibration, and the paid-budget checkpoint before final
evaluation. Three adversarial tests check that it rejects changed feedback and
omitted paid attempts, and retains rejected model calls. Its complete-study path
still needs validation against the terminal real experiment.

Final learning-chain and execution audits are still required after execution.
Multiple sequential task orders, single-version replacement, and old-task banks
remain a separate required experiment. This factorial does not close scheme three
or the overall three-scheme goal.
