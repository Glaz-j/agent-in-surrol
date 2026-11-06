# Repair v3 checkpoint-03: public-evidence regression audit

Date: 2026-11-07. Scope: BiPegTransfer, original P0 and B2/B3/B4 round 0,
development seeds 4 and 5. This is retrospective diagnosis, not a new benchmark
or a prospective case-selection result.

**Two separate findings:** (1) a public `Move.reached=False` does not imply
episode failure: P0 seed5 is an observed counterexample; (2) the actual B3/B4
requests contain seed5's successful final outcome but omit that intermediate
false-to-later-success sequence. The second finding is a feedback visibility
gap, not a missing-case claim and not proof that removing a guard would repair
the candidate.

## Evidence boundary and immutability

- Checkpoint: `82e02fa` (checkpoint-03); manifest
  `3b68cabe1553b8d984c25bab3154f2d345f1765425188bf9ec1b56eaa0cc45f5`.
- Read only public Python cells, `native_replay/messages.json`,
  `calls.jsonl`, `tool_turns.json`, and frozen selection/feedback/request
  provenance for the first three closed slots. Frozen feedback files contain
  seven selected cases; only entries corresponding to seed4/seed5 are used in
  this diagnosis. No other scene's episode was inspected for this task.
- All 24 public episode files (three files for each of eight policy/seed pairs)
  and the 12 slot selection/feedback/request/prompt-metadata files were compared
  byte-for-byte with `git show 82e02fa:<path>`; all matched. Selection canonical
  self-hashes were independently recalculated.
- No `host_diagnostics` file, private contact state, additional scene, simulator,
  model request or candidate execution was accessed/run. The public return
  field `Gripper.grasp_constraint` below is not a private contact inspection.
- No source, frozen run, feedback, policy or selection was modified. This
  retrospective note is published separately and is not sent to the running
  v3 optimizer.

P0 full policy identity is
`59732c5b0bf043b530bde9a2b826d9ee9777fa4b43e63b2101cc99a17d78d2c2`.
The three candidate identities are:

| Label | Candidate SHA256 |
|---|---|
| B2 | `2e6a4ff3ff026a78be42aeecc84464ad0a31ec67cc09f7705c8e303540cfab4f` |
| B3 | `91522192c3f32bde2ec7dcdc3a5d58dcee36a1428f198f8abe6eba584cf2a58f` |
| B4 | `abf7af7610508671db7f96e074705b44b05a84953e2afd14948f5d20307df612` |

## Observed outcomes and stopping points

Success is taken from public final State/printed native outcome and the already
verified checkpoint verdict, never the assistant's finish self-assessment.
`steps_left` is also checked against the fixed 50-step horizon.

| Policy | seed4: outcome / final step / remaining | seed5: outcome / final step / remaining |
|---|---|---|
| P0 | failure / 44 / 6 | success / 42 / 8 |
| B2 | failure / 18 / 32 | failure / 14 / 36 |
| B3 | failure / 20 / 30 | failure / 28 / 22 |
| B4 | failure / 36 / 14 | failure / 13 / 37 |

No candidate here ended by horizon truncation or a Python exception. Every
candidate seed5 run has **zero set_gripper calls**: all stopped before the first
donor closure. This is visible directly in the complete public primitive ledger.

### seed5: successful P0 despite a false motion-completion flag

P0 public ledger index 3, cell 3, is the donor descent:

- step 6 → 12, six allowed/used primitive steps;
- `reached=False`, `final_dist=0.001838431986358657`;
- `terminated=False`, `truncated=False`.

P0 then executes donor closure (index 4, step 12 → 15) and lift (index 5,
step 15 → 20). Its public cell-3 stdout contains
`State(step=20, steps_left=30` and `holding=True`. At cell 7,
the public final State is step 42, `success=True`, goal distance 0.01873.
Thus the observed primitive flag is not equivalent to task failure.

The candidates' public traces and code establish the following stopping logic:

| Candidate | Public donor-descent sequence | Source association | Remaining at exit |
|---|---|---|---|
| B2 | index 8: step12, false, distance 0.001838431986358657; index 14: two-step refinement ends step14, false, distance 0.001599170367924433 | cell1 `precise` lines45–51 returns false after refinement; cell2 lines30–31 returns before `jaws` | 36 |
| B3 | index9: step13 false, distance 0.0022349344224286195; index14: step16 false; a retry hover then descents end at steps25/28, both false | cell1 `source_grasp` lines43–45 prints `source approach incomplete` and returns false; cell2 retry ends with `source retry did not establish ownership` | 22 |
| B4 | index11: step13 false, distance 0.0022349344224286195; no further stateful call | cell2 lines47–49 prints `Source descent did not reach the grasp point`, then returns before closure | 37 |

The code/trace association is strong for these particular branches: their
printed labels, call sequence, return values and absence of any closure agree.
It is still an association reconstructed from source and outputs; the ledger
does not record an executed Python source-span ID.

**Budget distinction:** local move caps (6/7 plus 2/3 refinement steps) were
exhausted while the episode still had substantial budget. “Global horizon
exhaustion” is therefore not an explanation for these seed5 exits.

### seed4: donor descent completes, but pickup remains unsuccessful

P0 reaches the descent target at step10; donor closure ends step13 with public
`grasp_constraint=False`; the lift reaches its target at step18, but the public
State says `holding=False`. It continues through carry/handoff/delivery and
ends unsuccessfully at step44.

- **B2:** the descent/lift distances and step endpoints match these P0 public
  records (steps10 and18). After lift, stdout states
  `Acquisition failed: no attachment after lifting`; cell2 lines39–41 returns.
  This avoids subsequent futile phases but does not fix pickup.
- **B3:** descent ends step11; closure takes four steps; lift ends step20 with
  `source lift False 30`. Cell2 lines36–38 applies `remaining < 34` and prints
  `source grasp failed; insufficient budget for a complete retry 30`.
  This is an explicit policy budget guard, not a simulator timeout.
- **B4:** first lift ends step20 with `holding=False`, remaining30. Its
  `steps_left < 29` retry guard does not fire. A second descent, closure and lift
  end at steps29/32/36; post-lift holding is again false. It prints
  `Source pickup failed; handoff suppressed` and exits with 14 steps left.

At B3's first failed seed5 approach, step16 leaves **34** steps, so its strict
`remaining < 34` guard does not block retry. This contrasts with seed4's
remaining30. The observed values can be associated with that exact source
boundary without claiming that the threshold is optimal.

**Public-signal caution:** P0 seed5's closure also reports
`grasp_constraint=False`, yet its later State says `holding=True` and the
episode succeeds. Closure's constraint flag alone cannot establish pickup
failure. The stronger evidence here is the later public State after lifting.
The physical reason for seed4's missing attachment is **unknown in this audit**;
no peg-contact or simulator-bug claim is made.

## First command difference is earlier than the stopping decision

“First difference” depends on what is compared. Read-only state-query counts
differ immediately and do not move the robot. For **stateful commands**, using
primitive ordinal rather than raw ledger index:

| Candidate | Earliest stateful difference from P0 | seed4 / seed5 detail |
|---|---|---|
| B2 | first `move_to_both` | receiver hover y changes from 0.016 to 0.01881 / 0.01885; explicit tol0.003 and max_steps9 replace null/8 |
| B3 | first `move_to_both` | receiver hover y changes to 0.01262 / 0.01270; max_steps10 replaces8 |
| B4 | second stateful command, donor descent | first approach kwargs match P0; descent adds a live yaw target and max_steps7 instead of null/6; seed4 target x/y also changes by about 0.00001 |

In seed5, P0's next action after the false descent flag is closure, B2's is
refinement, B3's is refinement followed by retry, and B4's is return. These are
observed control-flow differences. They are **not controlled single-edit
comparisons**: geometry, yaw, caps, closures, retries and other later logic were
rewritten together. Neither equal summary distances nor matching high-level
arguments prove equal low-level trajectories.

## What B3/B4 actually received

In all three frozen selections, list entry4 maps to seed4 and entry5 to seed5
(zero-based indexes, sorted rank order):

| Entry / rank | Case ID | Frozen initial identity |
|---|---|---|
| 4 | `case_a596d7ecfca28360985b72d0` | `371c188c75ec5be3768765ea416c6abbedf6ecaed93e50ca6d2e8561d149494e` |
| 5 | `case_00b27b9734a72b21c6ada370` | `5c11170d1440a3cab62c6ea523b382515e13330033556c4c9b744d067dfe9a30` |

The **complete model_payload**, parsed from the actual request user message,
equals the corresponding frozen feedback object exactly. It follows the
literal heading `Public development evidence:\n`. Its canonical UTF-8 hash
also matches prompt_metadata, not merely a self-declared feedback status:

| Method | selection_sha256 (recomputed) | Actual request body SHA256 | Exact embedded model_payload SHA256 |
|---|---|---|---|
| B3 | `a416116d931a6a752ae7d2b3c78fcbee2dd0f85b436ba956f5d2e43dd8a2c494` | `c45ba4587434b1cabb8e317f37bd7148c9a6c7ac4d12341aac76639d247dc748` | `570a1d967ef05c61d1368baf8ae6a46c74ed6c48944a4f4b825167feb364c3b1` |
| B4 | `2a4fe6d59be7b267f36f7bdb449bf37488af1dd18bd55ff3adb2627630bf9fc4` | `bbf8fe98bc4082504e9ce14eb054b6444bcfce521342ad83a850d26f53e0cc24` | `534fdc2557a20aec781295e2e35ee672581aac2dd774d8f2ab1edb764eb0d1d8` |

Exact embedded payload intervals in the decoded user-content string are
[38481,39899) for B3 and [38481,50560) for B4, measured in Python string
characters, not raw JSON byte offsets.

Both actual requests contain this seed5 case prefix verbatim:

```json
{"summary":{"ended_cell":7,"env_steps":42,"environment_success":true,"exception_classes":[],"goal_dist":0.01873
```

This is an excerpt, not standalone JSON. B3 has **no trace field** for this case.
B4 has exactly these two trace entries:

| primitive_index | primitive | step_before → step_after |
|---|---|---|
| 22 | `set_gripper` | 41 → 42 |
| 23 | `view_env_state` | 42 → 42 |

Consequently neither seed5 payload contains descent index3, its false reached
value at step12, nor the step20 holding-true transition. The distinctive descent
distance `0.001838431986358657` is absent from both full user requests. They do
contain the source **program**, which is different from the missing
case-specific execution result.

For seed4, B3 includes the summary signature
`"primary_signature":{"arm":1,"kind":"post_lift_not_holding"}`.
B4 includes indices4/5/6/22/23: closure, lift, post-lift state and final pair.
The closure entry explicitly has `"cell_id":null` and `"public_returns":[]`;
this audit does not invent a unique returned-object/source-span binding for it.

B2's `model_payload` is null and its request explicitly says:

```text
No execution feedback or
previous candidate is supplied.
```

It is not evidence that B2 saw the above successful-prefix counterexample.

**Interpretation:** seed5 was selected and its successful outcome was visible.
The key prefix was not visible. This establishes a trace-window/compaction
visibility gap; it does not by itself identify whether event selection or
character truncation caused the omission. No builder/source change was made.

## AST association: what is feasible and what remains unknown

P0 has seven Python cells with mostly direct primitive calls; each candidate
has two cells, helpers and additional guards. An AST diff can reliably flag
new reads/conditions involving public `Move.reached`, `State.holding` and
`steps_left`, and locate literal boundaries such as B3's34 and B4's29.
It cannot by itself establish an unambiguous **dynamic** stage-to-line mapping
through reused helpers, aliases, retries and multiple calls within one cell.
The same helper's single `robo.move_to` AST node serves many robot phases.

For these two cases, public argument order, distinctive stdout labels and
recorded step endpoints support the manual associations above. Automatic
association should retain possible callsites/stages or mark **unknown** when
those clues are not unique. A null source cell or missing public return must
stay unknown. There is no general executed-source-span trace in these records.

These observations make a narrowly scoped, candidate-conditioned **exposure
descriptor** plausible for later study: changed public-result guards could be
associated with parent traces containing those public fields. A successful
parent episode with an intermediate false flag is a potentially useful
regression example. This is a feasibility hypothesis, not a measured selector
improvement, and it does not prescribe a repaired robot policy.

In this checkpoint, seed5 was already in the selected set and the existing gate
already rejected all three candidates. Therefore no benefit from changing
case membership has been demonstrated. Case selection and within-case feedback
visibility must be studied separately. Any future automatic rule must be frozen
before candidate evaluation, use only authorized development public evidence,
account for its own cost and ambiguity, and be compared under matched budgets.
It must not use these candidate outcomes retrospectively to claim prospective
selection accuracy or held-out generalization.

## Facts, supported inference, and unproved causality

**Facts:** public P0 seed5 succeeds after a false descent flag; candidate seed5
runs contain no closure and terminate with budget left; seed4 post-lift holding
is false; B3/B4's actual seed5 feedback omits the successful prefix.

**Supported local inference:** the new reached guards control the observed
early exits; B3's remaining-step boundary explains retry/no-retry selection in
these particular traces. This is source/trace reasoning, not branch
instrumentation or a physical intervention.

**Unknown/unproved:** whether removing or relaxing any guard would make a
candidate succeed; whether changed yaw/geometry rather than control logic
caused its physical state; the private physical cause of seed4's pickup failure;
whether another selected case/window would improve model output; whether an
automatic AST-to-stage mapper is accurate over the full development pool.
No hand-fixed candidate or counterfactual rollout was produced.

## Public file hashes for reproduction

P0 directories are `runs/offline-fixed-dev1-9-20261107/BiPegTransfer_s4` and
`BiPegTransfer_s5`. For each candidate, resolve
`runs/repair-development-v3-20261107/logical/search/BiPegTransfer_<METHOD>_r0/candidate_<SEED>.json`
to its frozen `physical_ref`. All indices below are zero-based ledger indices;
cell numbers and quoted source lines are one-based.

| Policy / seed | calls.jsonl SHA256 | native_replay/messages.json SHA256 |
|---|---|---|
| P0 / 4 | `963ca3a5d61fd04cf0f57386ac26aa039c893d43bfc3ab7ffa8d4419b07da213` | `4f08a4141d32be5991b8158604baf575bf32f0c26c3acca81adc5746936aa20b` |
| P0 / 5 | `bfc63a297d9de2783fed5c5d9b3cd14bcb34f3111490e263735276e41139200d` | `a9d2bdfe4b5c305690712ccac2317db5ca66a84d3250c739da4aeae35af215ac` |
| B2 / 4 | `6471b7580caaea7490b759cf529b3667bf93e4cad8613a2fa24d2950a2f4a9b1` | `e65d332aa3c5e9492404e4be04b16bdaae124c68b090790abe90f06c44c7ef43` |
| B2 / 5 | `0f4044f4e7ab514a2d4ea1eea1cf9561226838b2b53a6dac7ab47eafa89e867f` | `e018b172c7d4f8c62b693ec8afb978dd81206afb1f089ff4aa4807dd42205a2f` |
| B3 / 4 | `c5b5879da0ecc96486e37601285e487a956c9c28933db59e885c4c90e47aa845` | `62987e0bc0f114f90b08609650a5d1506bc122eedbdbe5b880d0b324cb714a8e` |
| B3 / 5 | `250eea93db259deaa2c7e8b792b4affe91987bbea2a4b443a47aaf029fed5f65` | `6769b2ba81a5744255bdc6cf33eaf1b732f6f63ae6c8d98f32d7379c29ac7c33` |
| B4 / 4 | `dbbcd07418fb7f8db49d4b941b2b4c9f08fdcd0ebfe44d414d743127b0c79dcb` | `e577b0bc96bb7e41029afffe48861702f9718f79b16f684923908e93dbc7894d` |
| B4 / 5 | `d3de38c67cb1d10c22b8c4e686349b2b5a60b44afa27f177c195601fe9c989e9` | `ebd0952a471b4c2bf00a8cefb5b556e66e6b222f0ca5d0921e21efc71d266159` |
