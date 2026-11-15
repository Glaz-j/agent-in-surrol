# Continuation recovery: narrower claims and tests after the latest literature check

Checked primary papers on 2026-11-16. This note changes research priorities,
not any frozen candidate, evaluation criterion or experimental outcome.

| Work | Relevant established mechanism | Consequence here |
|---|---|---|
| [ReSYNC, CoRL 2026, v2](https://arxiv.org/html/2606.18328v2), sections 4.1–4.3 | Alternates RL recovery learning with relational predicate/operator learning. Recovery targets are labeled by whether subsequent planning and execution succeeds; relational augmentation supports new contexts. | Neither joint skill/predicate learning nor downstream task completion as the recovery objective is sufficient novelty. |
| [CoRe, v1](https://arxiv.org/html/2608.14822v1) | Uses imagined continuations of a frozen VLA to choose a rejoin state and minimal physical restoration. | Returning a frozen policy to a viable continuation, preserving progress and minimizing restoration are already studied. |
| [RoboRecover, v1](https://arxiv.org/abs/2609.28952) | Replays action prefixes to reconstruct intermediate deviation states and evaluates completion of the original task, with fixed training/test splits. | Prefix replay and recovery evaluation are experimental infrastructure, not algorithmic contributions. Its released environments are candidates for later independent validation. |

The current body/predicate synthesis is an efficacy probe. Its runtime arguments
contain state, move context and remaining budget; they do not expose an explicit
representation of the remaining source program. Supplying whole source code to
the offline generator does not establish a continuation-conditioned runtime
method. The fixed xy scaffold also does not establish learned state repair.

A more specific hypothesis is that recovery should jointly reconcile physical
state and the live values consumed by an unchanged program suffix. This is a
proposed distinction, not a demonstrated absence of prior work. The existing
single-binding study shows harmful versus useful refreshes, but found no gains
over fixed xy; it cannot support the stronger claim.

Before building a larger method, require a discriminating mechanism experiment:

1. Compare physical-only recovery, variable-only repair, their fixed combination,
   and learned joint repair at identical physical/query/search budgets.
2. Test whether supplying source-derived future dependencies changes useful
   decisions beyond current geometry, attachment and remaining budget. Remove
   those dependencies in an ablation, and include semantically equivalent
   programs with different names and expression layouts.
3. Evaluate on held-out source programs, scenes and fault timings. Changes must
   improve full-task completion without consuming the continuation's budget;
   successful local grasp attachment alone is insufficient.
4. Compare direct source revision and random search under the same total budget,
   including compilation failures and offline probe costs. Do not name a simple
   local comparator after ReSYNC or CoRe without reproducing their mechanisms.

Until such evidence exists, retain the accurate description: an audited
development study of generated local recovery programs, with new-source transfer
and a general algorithm contribution still to establish.
