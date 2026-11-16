# Batch 013: descriptive review of unsuccessful attempts

This complete batch contains 30 attempts across two scene instances: NeedleRegrasp seed 871008 and MisOrient seed 871001. There are 26 native successes and four physical task failures, with no unknown native verdicts or infrastructure failures. All four unsuccessful attempts occur in the NeedleRegrasp scene. The other 11 configurations succeed on that scene, and all 15 configurations succeed on MisOrient. These are batch observations, not a complete method ranking.

The [machine-readable review](cause-review.json) covers every unsuccessful outcome and binds each annotation to sealed result and source hashes, trace pointers and code line locations. Validation establishes evidence provenance and coverage, not counterfactual causation.

## NeedleRegrasp, seed 871008

| Configuration | Environment steps | Remaining steps | Observed behavior |
|---|---:|---:|---|
| Direct tools, low | 19 | 31 | Receiver closure leaves the donor holding. Neither arm holds after donor release. Donor retreat uses its seven-step local limit; a subsequent state query confirms no receiver holding. The agent explicitly calls finish with failure status. |
| CaP, low | 50 | 0 | Neither arm holds after donor release and retreat. The program reads and prints receiver holding, but the subsequent delivery loop is not guarded by it. Two unheld delivery moves use 14 and five steps, exhausting the environment horizon. |
| CaP, medium | 23 | 27 | Donor release and retreat fail to establish receiver holding. A holding check triggers another two-step receiver closure. Holding remains false, and the program returns before its first delivery move. |
| CaP, high | 25 | 25 | Donor release and retreat fail to establish receiver holding. An additional two-step closure also fails; the holding guard returns before the delivery loop. |

All tool turns in these four episodes return normally. The direct-tools episode ends with an explicit failure report, while the three CaP programs return through their generated control flow. Normal execution or protocol completion is not physical task success.

The CaP programs contain live observations and feedback control. Medium and high include an unsuccessful local retry, while low continues delivery after observing failed handoff. Three failures leave environment steps available; only CaP-low exhausts the horizon. These distinctions should remain separate in the failure analysis.

A receiver holding=false value before donor release is not by itself a sufficient failure indicator. A [successful earlier PyRUA episode](../batch_004_B0/cause-review.md) had that value before release and holding=true afterward. The present reviews instead use post-release states, subsequent behavior and final native verdicts.

## Interpretation

These traces document unsuccessful handoff followed by different termination or continuation behavior. They do not isolate the causal effect of reasoning effort, establish why a particular grasp failed, or prove that another recovery policy would succeed. No counterfactual repair or replacement attempt was run. All four failures and their full request usage remain in the formal aggregate.
