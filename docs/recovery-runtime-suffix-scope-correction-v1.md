# Post-generation correction of monitor comprehension scope

The frozen three-request v1 generation has settled: matched_context and
unfed_context returned complete tool submissions but were rejected before
execution. All four monitors contain list comprehensions over continuation
operations. The inherited validator treats their bound iteration names as
undeclared global inputs. The matched_blind request timed out; it has no returned
candidate and unknown token cost. The original three outcomes remain immutable.

Correct this interface issue in a separate validator version. Track comprehension
bindings in Python evaluation order, allow them only within their lexical scope,
and continue to reject undeclared names, context shadowing, private fields,
identity/evaluator/absolute-clock reads, unsupported calls and mutable expression
constructs. Existing body and native candidate validation remain active. A
validation-only normalized AST is never used as executable candidate code.

Extract exact tool argument strings from the settled original responses. Validate
every returned pair with the corrected checker and compile it against all six
original sources. Retain all compilation failures. Do not edit generated monitors,
bodies, thresholds or budget heuristics; do not resample the missing blind branch.
No new model or physical execution occurs in this correction stage. Archive
original and corrected admission statuses separately and bind both to the raw
responses. This correction is post-generation and must be identified as such.

Before physical execution, publish the original complete generation audit, this
correction, raw submissions, compiled applications and the primary screen. Keep
all six candidate positions and all 48 cases per position, including the two
missing blind candidates. Only compiled applications may execute. A missing
candidate is unsupported, not a demonstrated physical failure; zero qualified
successes among unsupported positions cannot establish a context treatment effect.

The corrected monitor must compile without changing its executable AST; scope
tests cover nested and sequential generators, use before binding, escaping local
names, reserved-context writes and side-effect/identity restrictions. The native
compiler still verifies original source restoration. No success claim follows
from passing compilation; generated physical/query budgets and trigger behavior
must be tested on the declared development cases. The 38/48 fixed progress
baseline and reserved final seeds remain unchanged.
