# Fixed xy refresh transfers; broader refresh creates clean regressions

All **62 native attempts** completed and passed the execution, decision/write,
initial-state and disturbance audit. No model was called and no attempt was
replaced. These are six newly generated development programs evaluated at the
previously exposed scene seed 1804, with clean and step-6 displacement conditions.
They are not a sealed final test or a learned-policy evaluation.

| Controller | Successes / all 12 planned cases | Unsupported | Executed | Steps | Queries |
|---|---:|---:|---:|---:|---:|
| Original source program | 2/12 | 0 | 12 | 493 | 76 |
| Simple physical recovery, no binding update | 5/12 | 2 | 10 | 406 | 158 |
| Fixed direct-position refresh | 9/12 | 2 | 10 | 389 | 156 |
| Fixed xy refresh | **10/12** | 2 | 10 | **388** | **155** |
| Fixed full refresh | 8/12 | 2 | 10 | 416 | 156 |
| Fixed open-jaw refresh | 9/12 | 2 | 10 | 393 | 155 |

Source 101 BiPegTransfer remains unsupported in every recovery arm; its two
cases were not executed with a fallback and are not labeled simulator failures.
Among the **ten common supported cases**, the original solves 2/10, physical
recovery 5/10, partial 9/10, xy 10/10, full 8/10 and open-jaw 9/10. Coverage and
completion must be read together. All recovery controls retain the same source
action parameters and simple physical recovery. Open-jaw has multiple binding
update opportunities; the other update controls have one.

## Mechanisms and regressions

The [behavior analysis](behavior-analysis.json) checks 150 paired trajectories,
including complete actions, public primitive records and final states.

- Physical recovery fixes three clean failures without binding changes.
- Fixed xy refresh fixes all five shifted failures relative to physical recovery
  and preserves its five clean trajectories exactly. On those five common clean
  successes, both use 190 steps and 78 queries.
- Partial refresh fixes the same five shifted failures but loses source 100
  NeedlePick in the clean condition. At step 30, both branches have the same
  physical prefix and old/fresh snapshots. Updating `g` changes the historical
  grasp height used by `g[2] + 3.5*u` after the needle has already been lifted.
  The first physical-action difference is at the same step. Fixed xy avoids
  this regression. Their nine shared successful cases have identical aggregate
  costs: 354 steps and 145 queries.
- Full refresh also loses source 100 BiPegTransfer clean. Its first divergence
  at step 17 jointly changes `g1`, `high`, `handoff1` and `s1` before the handoff
  motion. The current traces cannot isolate which write is sufficient to cause
  that failure; controlled single-binding continuations are the next test.
- Open-jaw refresh fails source 100 BiPegTransfer under displacement, which xy
  solves. This is a different failure from the clean full-refresh regression.

These are descriptive comparisons of complete controllers. Even equal prefixes
and a first differing write do not by themselves isolate one binding's causal
effect when multiple writes or subsequent decisions differ. The new controlled
intervention interface retains the observation/physical-recovery scaffold and
changes only one binding at one site. It includes scalar reference values and
observation objects as well as vector coordinates.

## Cost and research decision

New cost: **62 attempts, 2,485 physical steps, 856 public queries, zero model
calls, zero invalid executions, zero unknown step costs**. The six original
replay qualification attempts and source acquisition costs are additional.
Lower total steps from an unsuccessful controller are not equivalent task
efficiency; paired-success cost comparisons retain exact case lists.

The strongest observed controller remains a fixed xy rule. This screen
establishes a limited new-source transfer result and reveals counterexamples
to broader refresh. It does not establish automatically learned semantics,
independent discovery stability, or advantage over simple controls. Do not
expand the earlier rejected generated policies to the final benchmark.

[Complete audit](final-audit.json) · [Behavior analysis](behavior-analysis.json) ·
[Frozen protocol](../../docs/recovery-fresh-source-screen-v1.md) ·
[All raw attempts](../../runs/recovery-fresh-source-screen-v1-20261116) ·
[Next controlled-intervention protocol](../../docs/recovery-binding-interventions-v1.md)
