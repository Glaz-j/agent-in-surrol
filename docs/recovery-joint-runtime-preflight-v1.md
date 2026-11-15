# Joint recovery native runtime preflight

This is an infrastructure test, not a learned algorithm result. Four paid native
episodes compare a compiled applicability tree against an equivalent explicit
monitor on two exposed development cases: NeedlePick scene 1300 mixed and
BiPegTransfer scene 1300 strong. There are zero model calls and no retries.

The common base is the historical `actions_simple` candidate. Both controllers
use the same local recovery body, containing a one-step gripper command, a fresh
observation and, when budget/termination permit, a one-step move toward the
original operation target. This test body is manually constructed for runtime
validation; it is not a model discovery or proposed benchmark policy.

The explicit predicate is `not result.reached`. The comparison tree is fitted
from clearly marked synthetic corner cases spanning the eight public feature
ranges, with artificial positive labels for unreached targets and negative labels
for reached targets. It is deliberately equivalent to the explicit predicate.
These synthetic labels are test fixtures, never robot learning evidence.

Both variants retain the same base action edits, source continuation, checkpoint
layout, fixed-check transport and 50-step horizon. Compile all applications and
publish the manifest, implementation hashes and fixtures before native execution.

Acceptance requires complete accounting of four attempts; valid native replay;
the same initial states, exact physical actions, final states and query counts
between the paired controllers; unchanged source cells/layout; and agreement
between every observed monitor firing and the tree's prediction from the native
checkpoint features. Observe both true and false predicate outcomes across the
cases and at least one recovery spanning two physical steps. Preserve failures
and report any unmet condition without retrying or changing frozen fixtures.

Passing validates this compiled predicate and body on these native trajectories.
It does not validate the statistical learner, automatic body generation,
independent-search stability, task transfer or arbitrary generated predicates.
