# Recovery context preflight: implementation passes, no observed benefit

All 24 native attempts completed with valid audited evidence. The four arms
tested the same six cases: three source programs, each with two new initial
seeds under the fixed strong attenuation condition. These are six distinct
cases, not 24 distinct scenes or the final 100 normal-scene benchmark.

| Controller | Success / 6 | Physical steps | State queries | Trajectories identical to simple / 6 |
|---|---:|---:|---:|---:|
| Simple recovery | 6 | 245 | 67 | 6 |
| Learned state representation | 6 | 245 | 67 | 6 |
| Learned state and geometry | 6 | 245 | 67 | 6 |
| Learned geometry and continuation | 6 | 245 | 67 | 6 |

The audit verified 96 checked decisions and offline/compiled feature and
decision agreement. Total new cost was 980 physical steps and 268 public state
queries, with zero new model requests. All learned arms used the same 40 old
development labels, nine scene clusters, depth-three tree capacity and baseline
retention rule. This preflight did not collect ten-seed training data.

## What the learned selectors actually did

Each arm made 24 checks and performed three positive-step repairs. The state
selector had support for 16 checks and retained the active baseline outside
support twice. Both richer representations had support for only five checks;
all three of their positive-step repairs came from retaining the baseline
outside support. No learned arm suppressed a baseline intervention or activated
a new intervention. None gained a task, lost a task or reduced physical/query
cost relative to simple recovery.

Thus this experiment passes the implementation gate but provides no evidence
that additional geometry or continuation information improves deployment.
Sparse support and the strong baseline remain central limitations. The next
research step is the separately frozen matched-feedback/no-new-feedback body
refinement and actual validation of any new behaviors. An expensive expansion
of these three representation arms is not justified as a demonstrated gain.

The existing perturbation controls mainly reduce translational action magnitude;
varying initial seeds does not itself introduce a new failure mechanism. Broader
failure families would require a separate frozen development/test design and
equally capable fixed-library controls, not retrospective relabeling of this
preflight or the previously exposed screening cases.

See the [complete native audit](final-audit.json),
[support and cost analysis](mechanism-001.json),
[analysis script](../../scripts/analyze_recovery_context_preflight.py), and
[frozen protocol](../../docs/recovery-context-preflight-v1.md).
