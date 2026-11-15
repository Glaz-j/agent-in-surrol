# Historical recovery interactions and the next algorithm

The completed `actions_simple` arm reaches **215/220**, compared with 210 for
the historical full winner and 211 for simple recovery without action edits.
It adds five successes with no losses against full, and four with no losses
against simple. Its 11,159 physical steps are 86 more than full and 222 fewer
than simple; its 1,753 state queries are 25 and 20 fewer, respectively.
All ten arms have completed and passed the [complete native audit](../results/recovery-winner-ablation-historical-v1-20261115/final-audit.json): 2,200 paid attempts and zero new model calls. The [layout mechanism record](../results/recovery-winner-ablation-historical-v1-20261115/layout-mechanism-001.json) localizes interventions in all 30 layout-sensitive gain cases.
The historical cohort is already exposed development
evidence, not a fresh final test.

| Completed arm | Clean / 100 | Strong / 60 | Novel / 60 |
|---|---:|---:|---:|
| Original fixed program | 94 | 41 | 25 |
| Historical full | 98 | 59 | 53 |
| Simple recovery | 98 | 59 | 54 |
| Actions + simple recovery | 98 | 59 | 58 |

All five improvements over full occur under novel attenuation. These fixed
program deployments are distinct from the earlier 99/100 online Astra result.

The [seven-arm checkpoint summary](../results/recovery-winner-ablation-historical-v1-20261115/completed-groups-003.json)
and [paired action-plus-simple comparison](../results/recovery-winner-ablation-historical-v1-20261115/actions-simple-comparison-001.json)
provide the counts, per-case gains, failures, costs and source hashes. Raw
episodes for both simple variants accompany this checkpoint publication.

The five remaining failures are GauzeRetrieve scene 1319 under clean, strong
and novel conditions, and BiPegTransfer scene 1319 under clean and novel
conditions. They cover two task/initial-scene pairs with repeated perturbation
conditions, not five independent initial scenes. This concentration is a
descriptive observation; it does not identify one shared physical cause.

The action-plus-simple controller retains the historical winner's checkpoint
layout and action edits, but replaces both its monitor and recovery function.
The now-completed `full_simple_body` arm isolates the recovery-function change:
it obtains 210/220 with exactly the same successful cases as full.

## Isolated monitor and recovery-function effects

| Completed arm | Monitor | Repair body | Success / 220 | Steps | State queries |
|---|---|---|---:|---:|---:|
| Full | Historical | Historical | 210 | 11,073 | 1,778 |
| Full, simple body | Historical | Simple | 210 | 11,082 | 1,728 |
| Actions + simple | Simple | Simple | 215 | 11,159 | 1,753 |

[Single-component checks](../results/recovery-winner-ablation-historical-v1-20261115/component-isolation-001.json)
verify that each adjacent comparison changes exactly its named field in the
frozen plan, and only the corresponding function body in the compiled code.
They check all ten source programs, executed applications, native result
identities and paired initial conditions across all 220 cases. ECM fallback
programs remain identical. The [completed-arm report](../results/recovery-winner-ablation-historical-v1-20261115/completed-groups-004.json)
provides cost and validity summaries; the final native study audit remains pending.

With the historical monitor, simplifying the repair body changes no success
outcome, adds nine physical steps and removes 50 state queries. With the simple
body fixed, replacing the historical monitor adds five successes without losing
any, at 77 additional steps and 25 additional queries. Thus the improved monitor
is sufficient for those five gains **conditional on the simple body and the
fixed action/layout settings**. The untested simple-monitor/historical-body
combination prevents a claim that the monitor alone explains every interaction.

There is no completion-rate advantage for the complex body in this contrast.
The body-only simplification also reduces zero-step repair invocations from nine
to four (48 total in each arm), without changing any completion outcome. Fewer
zero-step invocations is therefore not by itself evidence of a better policy.
The 215 result does not establish a need for new multi-step recoveries: the gains
already come from simple continuation under different applicability conditions.
New recovery behaviors must earn their role on failures that existing recoveries
cannot solve, with separate transfer evidence.

## Removing the extra checkpoint layout

The completed `full_original_layout` arm scores **180/220**, versus full's 210.
Restoring the winner's extra checks gains 30 cases without regressions: ten each
on NeedlePick, PegTransfer and BiPegTransfer. The three task families were present
in historical development; this contrast alone is not evidence of transfer to
unseen task families.

Without the extra checks, all 35 repair invocations take zero physical steps.
Its action files and final states match `actions_only` byte-for-byte on all 220
cases, while it makes 430 additional state queries. See the
[paired physical comparison](../results/recovery-winner-ablation-historical-v1-20261115/original-layout-comparison-001.json)
and [completed-arm summary](../results/recovery-winner-ablation-historical-v1-20261115/completed-groups-005.json).
The equal-priority layout control has also completed at **200/220**. The winner
adds ten successes, all on BiPegTransfer, with no regressions. It uses 24 fewer
physical steps and 168 more state queries than that control (11,097 steps and
1,610 queries). The final study audit is still pending.

The frozen control named `full_uniform_layout` assigns priority 1 to every legal
cut and breaks ties in source order. It therefore selects the earliest eligible
cuts, **not evenly spaced or randomly sampled cuts**. Both layouts have an upper
bound of two added cuts. On the six evaluated PSM programs, the winner actually
adds 0, 1, 2, 2, 1 and 2 cuts, while this control adds two to each program.
The comparison removes the winner's structural priority rule under the same
upper bound; it does not hold the actual number of cuts fixed or compare against
every reasonable placement strategy. Artifact and protocol identifiers remain
unchanged so this clarification does not alter the running experiment.

Separately, a [three-case native diagnostic](recovery-missed-probe-findings-20261115.md)
confirms that the old training sampler omitted beneficial intervention sites.
These checks address different choices: where the compiled program can be
interrupted, which available states receive training probes, and when the deployed
monitor actually invokes recovery.

## Bound evidence

[Interaction traces](../results/recovery-winner-ablation-historical-v1-20261115/interaction-traces-001.json)
contain every combination-only success, the adverse interaction, and every full
failure: 18 cases, each with five completed arms. The analyzer checks all five
220-case matrices, initial-state pairing, result equality, compiled applications,
and hashes of messages, public traces and final states. It records no new trials
or model requests. Its hash and all input hashes are included. This is a
descriptive extraction, not a replacement for the full execution/cost audit.

The four-bit outcome order is original / action edits / recovery / full:
160 cases are `1111`, 22 are `0011`, 12 are `0111`, eight are `0101`, eight are
`0001`, one is `0010`, and nine are `0000`.

## Missed grasp despite completed tool motion

`evaluation-p5-s1312-novel` (GauzeRetrieve) is the adverse interaction. Recovery
without action edits extends descent by three steps at step 19, then succeeds
at step 42 with the object held. The full controller does not extend descent;
after closing and lifting, its fresh step-30 observation reports no object held.
The monitor fires at steps 30 and 38, but both repair invocations use zero
physical steps. Final success is false with 12 of the 50 steps still available.

The bound full application's recovery function immediately returns when
`result.reached` is true, and also refuses a closed-gripper move when no object
is held. Both recorded late checkpoints have a reached move and no held object.
Thus the observed invocation cannot regrasp even though the monitor detects a
condition that warrants attention. The full descent's terminal distance is
0.001446 world units, below the monitor's 0.002 distance threshold at world scale
5; the descent is reported unreached but receives no recovery there.

These traces identify a mismatch between what the monitor detects and what its
repair body can handle. They do not prove that a new regrasp sequence would fit
the remaining budget or succeed. Action edits change the physical prefix, so
the arm comparison is not an isolated intervention effect at step 30.

## Budget-sensitive successes and missed early repairs

Eight PegTransfer novel cases succeed only with both action edits and recovery
among the four factorial arms. In the representative scene 1310, recovery-only
fires at step 20 but performs zero steps; full performs three repair steps there
and eventually succeeds at step 49. Simple recovery without action edits uses
five repair steps there, reaches transport late and exhausts the 50-step horizon.
The same simple controller succeeds when combined with action edits. This
supports evaluating the whole continuation and its budget, rather than judging
a repair by immediate movement alone. It does not isolate which action edit is
responsible; faster descent and the increased final-move cap are combined here.

Four BiPegTransfer novel scenes (1314 through 1317) succeed under simple recovery
and fail under full. Simple repairs an incomplete held-object lift at checkpoint
3 using three or four steps. Full skips that repair; later alarms in three of
these scenes consume zero steps. For scene 1314, full's lift error at step 19 is
0.076289 world units while the arm holds the object. Simple repairs at that point
and finishes in 46 steps; full reaches the horizon without completing the task.
The original full-versus-simple comparison changes the monitor and body together.
The completed single-component contrasts above now isolate the monitor change
with the simple body fixed, and preserve these four gains. They still do not
isolate the effect of an individual checkpoint intervention.

## Implication for the candidate algorithm

The updated target baseline is action edits plus simple recovery, not just the
old 210 winner. A candidate joint synthesis method should address two concrete
questions within one mechanism:

- When does an existing recovery help the **remaining program** complete under
  the same physical budget? Learn its applicability from paired continuation
  outcomes, including regressions and cost.
- When no existing recovery works, can newly generated bounded multi-step code
  recover a failure that continuation alone cannot? Learn its applicability
  again after changing its behavior.

The current interface already permits bounded multi-step repair bodies; adding
a new syntax is not the research contribution. Single-checkpoint continuation
probes already exist too. A new study must explicitly specify the downstream
intervention policy, verify identical pre-intervention physical prefixes, and
keep evaluator-only success labels out of controller features. Negative or
zero-step interventions must remain in both the data and cost accounting.

The frozen independent-search protocol is unchanged. It first tests whether
feedback and acquisition outperform matched-budget resampling, using disjoint
screening programs and scenes. These historical trace findings may inform a
later declared development study, but must not silently alter that frozen
protocol or be presented as unseen generalization evidence. The fixed-library
plus learned-trigger and fixed-trigger plus generated-code comparisons remain
necessary before claiming a useful joint mechanism.
