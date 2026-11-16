# All four refined recovery bodies: complete 48-attempt development screen

All **48 native attempts passed the final audit**. No candidate passes the
original expansion gate, and none exceeds the stronger contact-tolerance
control. See the [complete comparison](tolerance-comparison.md), its
[case-level evidence](tolerance-comparison.json), and the [final audit](final-audit.json).

| Body | Clean, either trigger | Fault, either trigger |
|---|---:|---:|
| Matched-feedback candidate 0 | 3/3 | 1/3 |
| Matched-feedback candidate 1 | 3/3 | 0/3 |
| No-outcome-feedback candidate 0 | 3/3 | 1/3 |
| No-outcome-feedback candidate 1 | 3/3 | 0/3 |
| Hand-written 0.5 mm tolerance control | 3/3 | 2/3 |

The strongest generated bodies recover NeedlePick but lose PegTransfer relative
to the simple tolerance control. All bodies retain the three clean successes;
no candidate recovers BiPegTransfer. Matched candidate 0 uses the same 145 steps
as the tolerance control on their four common successes, with 66 versus 65
queries. Unfed candidate 0 uses 146 steps and 66 queries on those same successes.
Neither the full-case cost totals nor failure termination times establish a
speed improvement. Generated and fixed triggers have identical completion
outcomes for each body. These are paired variants of six cases, not 48 distinct
scenes or independent searches.

New execution cost: **48 attempts, 1,838 physical steps, 883 public state
queries, zero model calls**, with no invalid executions or unknown costs.
The corrected generation stage separately used two calls and 54,836 tokens;
the local synthesis chain including the initial generation and failed schema
iteration used six calls and 148,698 tokens. Earlier source acquisition and
control development are additional costs, retained in the linked provenance.

Do not expand these candidates to the final benchmark. The next mechanism
study must establish useful information or behavior beyond the simple controls;
the independent-search study remains separate and unfinished.

## Frozen design

The [frozen manifest](../../runs/recovery-grasp-refinement-screen-v1-20261116/manifest.json)
retains four bodies × two applicability variants × three tasks × clean/fault:
**48 eligible native attempts**, zero model calls and zero unsupported slots.
Every body is exactly the returned code; generated/fixed applicability separates
body effects from trigger effects. Source motions, fixed xy state updates,
check sites, horizon and recovery caps remain shared.

The [generation audit](../recovery-grasp-refinement-v2-20261116/final-audit.json)
binds all 24 compiled applications and all request costs. Complete native/API
audit, normal regressions, actual physical recovery and common-success costs
were required before any expansion decision. No outcome was available at freeze.

A separately frozen [contact-tolerance control](../../docs/recovery-grasp-tolerance-control-v1.md)
tested whether a simple parameter change explains any benefit. The original
candidate expansion criterion remains unchanged; this control is additional
evidence needed for interpreting mechanism and novelty.
