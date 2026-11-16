# Batch 017: descriptive review of unsuccessful attempts

This complete batch contains 30 attempts across NeedleRegrasp seeds 871001 and 871005. There are 21 native successes and nine physical task failures, with no unknown native verdicts or infrastructure failures. Seed 871001 has 12 successful configurations and seed 871005 has nine. These are batch observations, not a complete method or reasoning-effort ranking.

The [machine-readable review](cause-review.json) covers all nine unsuccessful attempts and binds each annotation to sealed result/source hashes, trace pointers and generated-code locations where applicable. Validation establishes provenance and coverage, not counterfactual causation.

## Seed 871001

| Configuration | Environment steps | Remaining steps | Observed behavior |
|---|---:|---:|---|
| CaP, low | 50 | 0 | Donor release at step 17 leaves neither arm holding. After retreat, the program reads and prints receiver holding but does not guard delivery on it. Three unheld delivery corrections consume 12, 12 and seven steps, exhausting the horizon. |
| CaP, medium | 22 | 28 | Two receiver closures report neither blocked jaws nor an established grasp constraint. The generated two-attempt loop returns before donor release. The donor still holds the needle at the final state. |
| CaP, high | 22 | 28 | Donor release at step 18 leaves neither arm holding. After retreat, a holding check triggers a small closed-jaw lift. The lift reaches its target, but holding remains false and the program returns before delivery. |

All three programs contain live observations and feedback checks. Their behavior differs: medium retains the donor grasp, high attempts a lift after releasing it, and low continues unheld delivery. Only low reaches the environment horizon.

## Seed 871005

| Configuration | Environment steps | Remaining steps | Observed behavior |
|---|---:|---:|---|
| Direct tools, medium | 28 | 22 | Donor release at step 25 leaves neither arm holding. Retreat and a subsequent state query confirm no receiver grasp. The agent explicitly finishes with failure status. |
| ReAct, low | 37 | 13 | After unsuccessful handoff and donor retreat, the agent observes the state and emits a think action. An eight-step recovery approach reports reached=false; the agent explicitly finishes with failure status. |
| CodeAct, low | 35 | 15 | A generated cell prints unsuccessful hover/descent results and proceeds to closure and donor release. Subsequent code tries paired donor retreat and open-jaw receiver movement toward the observed grasp point. Receiver motion remains incomplete; the final response describes failure. |
| CaP, low | 36 | 14 | After unsuccessful handoff, the program reads holding and executes one 14-step unheld delivery correction. It then checks before/after holding and returns. |
| CaP, medium | 22 | 28 | Donor release at step 18 leaves neither arm holding. After paired retreat, a small closed-jaw lift reaches its target without establishing a grasp; the holding guard returns before delivery. |
| CaP, high | 26 | 24 | A pre-handoff hover retry succeeds. After unsuccessful handoff and retreat, an additional two-step closure and two-step lift fail to establish holding. The program returns before delivery. |

The direct-tools and ReAct episodes have explicit failure finish status. CodeAct's final narrative describes failure, while its adapter finish status is unknown; the independent native verdict is false. CaP's normal policy return likewise does not establish physical success. Every tool turn in these nine episodes returns normally, and every model request has reported usage.

## Interpretation

These traces distinguish unsuccessful handoff, feedback-driven local retries, early return, delayed holding checks and horizon exhaustion. All nine failures remain in the aggregate with their full reported usage. Eight leave environment steps available; only CaP-low on seed 871001 exhausts the horizon.

Receiver holding=false before donor release is not sufficient by itself to establish failed handoff: a [previously reviewed successful episode](../batch_004_B0/cause-review.md) acquired receiver holding after release. The descriptions here use post-release and post-recovery states, except for CaP-medium on seed 871001, where the donor is never released and the attempted transfer remains incomplete.

The ReAct and CodeAct final responses attribute failed recovery to reachability. Their traces establish that the attempted motions did not reach their targets; they do not prove every possible recovery impossible. No counterfactual repair, replacement attempt or test-time method change was performed.
