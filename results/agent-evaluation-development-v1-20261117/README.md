# First core-method development slice

This slice runs all five required methods on the already-exposed NeedleReach
seed 0, high effort, clean environment. It checks implementation and measures
real per-method costs; it is not a performance ranking or a formal test set.

The shared source/asset hashes, five-case order, 100-request and 900-second
per-episode budgets are frozen in `protocol.json` before dispatch. Each episode
gets a fresh process with a 960-second process-group deadline, workspace,
conversation and model-generated program. The entire slice has at most five
episodes and 500 client generation requests; stop after an episode if reported
total tokens reach 1,500,000, if usage becomes unknown, or if infrastructure fails.
The token threshold is a stopping rule, not a provider-side hard cap.

No failed case is replaced, and task failure or generated-code failure alone
does not remove a method. All attempts and raw receipts are retained. Partial
request claims are included even if an episode is killed before writing its
final result. The broader development ceiling remains 150 episodes; these five
consume five of that allowance when attempted.

ReAct is a sparse explicit reasoning/tool interaction adaptation. CodeAct keeps
text execute blocks and feedback refinement; CaP recursively synthesizes missing
helpers before one policy execution, whose code can observe and retry locally.
The five methods receive identical shared task/API/knowledge/initial-state text.
No additional few-shot demonstrations are added for any group at this stage.
PyRUA uses the unchanged vendored online runtime with the common evaluation
request cap and task-specific scoring corrections.

The common meter counts policy generation, helper generation, execution repair
and protocol closure together. Report the raw usage buckets; do not substitute
the vendored runtime's zero-filled optional counters for the audited meter.

Before dispatch, nine offline contracts pass in the compatible WSL environment:
shared information/scoring, preserved legal tool batches, CodeAct persistence and
physical side effects, CaP recursion and shared budget, definition-time effects,
provider failure accounting, missing usage/wrong model, and killed-request claims.

Status at freeze: implementation validation complete; live slice not yet run.
