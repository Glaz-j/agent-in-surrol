# Batch 018: execution-outcome review

The complete batch has 30 audited episodes, 29 native successes and one native failure. This descriptive review covers that failure and is bound to the sealed evidence archive. It does not replace any trial or modify the frozen protocol.

## BiPegTransfer, seed 871001, CodeAct-low

The native verdict is unsuccessful at the 50-step environment horizon. All eight Python turns and the finish turn returned normally. Five client requests reported 67,588 total tokens, with no unknown usage records or provider/host failure.

| Trace index | Environment step | Observed event |
|---|---:|---|
| 7 | 20 | Donor arm 1 holds the block after lifting. |
| 15–16 | 30 | The first handoff closes receiver arm 0 and releases the donor; receiver holding is true. |
| 19 | 31 | A repeated handoff block opens the receiver during its hover movement; neither arm holds afterward. |
| 22–23 | 38 | The repeated block finishes without establishing holding. |
| 27–28 | 46 | A newly generated recovery descends, closes and lifts; receiver holding becomes true again. |
| 30 | 50 | Delivery consumes the four remaining steps, reports reached=false and truncated=true, and ends without holding or task success. |

The client-visible response to request 003 contains two identical `<execute>` blocks, corresponding to byte-identical workspace cells 005 and 006. The second block repeats a side-effecting handoff after the first has established receiver holding. Request 001 also contains duplicate state-query blocks; those queries consume no environment steps and are distinguished from the later physical actions.

The final delivery Cartesian residual is 0.013732990467969197 in environment coordinates. The release in cell 008 is guarded against an exhausted environment and does not run after step 50.

These observations establish the response contents, executed sequence and state transitions. They do not determine whether duplication originated in upstream generation or proxy message assembly. They also do not prove that removing duplication would have completed the task: no counterfactual trial was run. The framework and transport qualification remains consistent with the published CodeAct block audit and proxy source review.

Machine-readable source hashes and exact locators are in [cause-review.json](cause-review.json). The validator confirms complete failed-case coverage and source bindings against [audit.json](audit.json) and the sealed archive. Provenance validation does not establish counterfactual causation.
