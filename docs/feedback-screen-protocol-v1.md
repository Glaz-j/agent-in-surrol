# Feedback-selection development pilot

Direction 6 uses the same twelve audited PegTransfer P0 calibration examples
for every treatment. The task is chosen because it has both successful and
failed calibration executions; NeedlePick and BiPegTransfer have no failures in
this bank. It is not selected using new candidate outcomes. All cases are known
development scenes, and the three failures share the same original seed.

Freeze four selectors and two independent generations per selector before model
requests. The prompt objective, original P0, full native API/task knowledge,
static contract, model route, high reasoning and 8192 output-token maximum stay
identical. Only the selected public feedback changes. Generation method names
are absent from the prompt. Rotate method order across the two replicates.

* Tail: round-robin selection from the ends of example traces.
* Uniform: deterministic farthest-point coverage of the concatenated event pool.
* Outcome-aware: failed examples first, prioritizing events near the first
  nonterminal unfinished movement; otherwise use the last event as the center.
* Contrast: match each failed example to its nearest successful example by
  public initial tip/object/goal geometry in metres. Prioritize the failed center
  and its neighboring events alongside the closest-index same-primitive events
  from the successful trace. Fill spare capacity with uniform coverage.

Every selector sees the same complete event pool and outcomes. Headers preserve
all twelve example outcomes and event counts. Events are whole JSON objects:
primitive arguments, returned progress fields and public pre/post arm states.
After selection they are restored to chronological order within each example.
Host case names, seeds, scenario labels, expert actions, host timing and hidden
state are absent from the model feedback. Example numbers only link historical
records. Matching provenance is archived separately, not supplied as a claimed
causal explanation.

The common ceiling is 8192 UTF-8 bytes, including headers. Frozen actual sizes
are tail 8083, uniform 7999, outcome-aware 8189 and contrast 8190 bytes (16-17
events each). This is a matched ceiling, not an identical token budget; report
actual provider input/output/cache counters and all invalid generations. No
padding or output repair is used. All generated candidates get the same twelve
development evaluations (96 if all eight generations are valid), using the
unchanged efficiency evaluator. A single failed generation remains a consumed
slot and cannot be silently replaced.

The nearest successful example is a geometric comparison, not a controlled
counterfactual. An unfinished movement may be benign; first-unfinished-event
selection is a declared baseline heuristic. Two generations on one task provide
an initial screening signal only. A useful result needs replication on another
failure bank and comparison with existing outcome-aware feedback mechanisms.

Entry points: `scripts/feedback_candidates.py` and
`scripts/evaluate_efficiency_candidates.py --generated <generation-root>`.
The existing generation and efficiency auditors verify raw responses, token
usage, candidate identity and evaluated outcomes. Selector tests additionally
cover immutable inputs, whole-event budgets and nearest-success pairing.
