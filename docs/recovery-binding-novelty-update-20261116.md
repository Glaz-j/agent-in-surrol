# Binding repair: updated novelty boundary and next falsification tests

Checked against primary papers on 2026-11-16. This note informs the research
decision; it does not change the frozen 54-run screen, its candidates, or its
admission criteria. No learned-policy success or transfer is established here.

## Closest mechanisms

| Work | Established mechanism | Consequence for this project |
|---|---|---|
| [MIND, arXiv:2610.19262v1](https://arxiv.org/html/2610.19262) | Compiles instruction-conditioned dependencies, intersects them with event footprints, and selectively refreshes cached regional judgments. Its objective preserves full-recomputation decisions under stated coverage and deterministic-pipeline assumptions while reducing semantic evaluations. | Dependency-based selective refresh is already studied in robotics. A contribution here must establish why some program values should deliberately retain historical meaning even when recomputation changes them. |
| [ContraFix, arXiv:2605.17450v2](https://arxiv.org/html/2605.17450v2) | Generates nearby failing/non-failing inputs, probes aligned execution sites, infers repair specifications from state contrasts, validates patches, and accumulates repair experience. | Runtime contrasts, inferred boundaries and reusable repairs cannot individually support novelty. Our paired binding interventions need an explicit advantage over outcome-conditioned direct source revision. |
| [DynaFix, arXiv:2512.24635v1](https://arxiv.org/html/2512.24635v1) | Iteratively feeds variable states, control-flow and call context to a patch generator; re-execution supplies revised debugging evidence. | Supplying program dependencies and dynamic values to an LLM is insufficient as a contribution. |
| [JDial, Program Repair via Direct State Manipulation](https://arxiv.org/html/1803.07522) | Uses programmer-manipulated intermediate variable values as repair specifications and synthesizes patches with quantitative preferences for preserving original behavior. | Intermediate-state manipulation and preserving unaffected program behavior have substantial prior art. Removing the human specification is a research requirement, not by itself proof of novelty. |
| [Code as Policies](https://arxiv.org/abs/2209.07753) | Generates embodied programs including reactive feedback loops and geometric computations. | Do not describe code-as-policy itself as inherently open-loop or unable to refresh state. Test newly generated programs, including already-reactive ones. |
| [ASPIRE](https://arxiv.org/abs/2607.00272) | Combines execution traces, autonomous diagnosis/repair, validated reusable skills and evolutionary exploration. | A generate–execute–repair loop and a transferable skill library are established baselines, not the proposed distinction. |

The MIND comparison is a difference in optimization target, not an empirical
comparison with its released implementation. Its room-level grounding pipeline
is not reproduced by calling our all-root refresh arm “MIND.” Likewise, the
other methods' reported benchmark scores are not comparable to SurRoL scores.

## Candidate distinction that still needs evidence

The proposed question is **which values in a continuing robot program should
track the current world, and which should retain a previously chosen reference?**
Observed program dependencies alone do not answer it. A height computed from an
earlier observation can be a useful transport reference; recomputing the entire
dependency slice may invalidate that reference even though every new value is
numerically current. Conversely, preserving an outdated grasp target may fail.

Our current shadow computation makes both old and fresh values available;
the policy chooses keep/full/xy/z writes under an intervention budget. Its
inputs describe dependencies, direct future uses and normalized changes. This
is an implemented action space and representation. The current direct-field
baseline is handwritten, and the four generated rules have not yet established
learned intent, discovery stability or source transfer. Renaming invariance is
only a representation check.

The narrow potential contribution is learning transferable **refresh versus
retain semantics** from complete physical continuations, then deploying the
result as a small program across new source programs. It must improve actual
continuation over simpler refresh rules. This is a research hypothesis, not a
claim that these ingredients or their combination are unprecedented.

## Tests that can reject the hypothesis

1. **Behavior replacement.** Compare each generated policy against no write,
   direct-position refresh, coordinate-only refresh, full refresh and the
   stronger multi-update open-jaw rule. Check actual selected writes and
   complete trajectories, not just final successes. This is in the frozen
   54-run screen; the shared physical recovery remains enabled.
2. **Feedback necessity.** The first paired/no-outcome synthesis is only one
   request per condition. If its policies help, repeat independent generation
   and add matched-budget fixed-guidance and mismatched-feedback controls.
   Existing independent recovery searches test another search space and do
   not establish this new synthesis procedure's stability.
3. **Equivalent programs, different expression.** Beyond alpha renaming, use
   newly generated programs with inlined versus stored observations, different
   temporary variables and conditional paths. Include generation failures and
   unsupported sources in coverage. The current interface covers only a
   subset of source structures; this work remains necessary.
4. **Changed semantic role.** Require scenes/programs in which preserving a
   reference helps and ones in which the analogous value must be updated.
   Define this challenge prospectively, without choosing examples by a
   candidate's outcomes. A constant “keep z” rule must not explain the result.
5. **Fair algorithm comparison.** Compare the eventual learner with equal-budget
   direct source revision and random candidate search. Count offline probing,
   generation and online sensing, including failures and original interface
   rejections. The current runtime observes every candidate slice; fewer
   writes do not automatically mean fewer sensing calls.

Do not widen to the full benchmark merely because a small cohort is saturated.
The frozen screen's expansion gate is provisional; newly generated source
transfer, independent synthesis and the requested ten-task evaluation are still
required. If generated rules reproduce fixed behavior or regress, revise the
representation or intervention space before purchasing a larger evaluation.
