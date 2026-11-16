# Contact-target refresh changes geometry but adds no completed tasks

All **24 native attempts passed the complete audit**, with no invalid executions,
retries or unknown costs. Neither new controller passes the frozen expansion
gate. Both historical controls reproduce their entire actions, public traces
(excluding wall time), final states, outcomes and costs. The new controllers
also preserve their respective clean baseline traces exactly.

| Controller | Clean successes / 3 | Fault successes / 3 | Steps, all 6 | Queries, all 6 |
|---|---:|---:|---:|---:|
| endpoint | 3 | 0 | 223 | 104 |
| tracked_endpoint | 3 | 0 | 224 | 104 |
| regrasp | 3 | 2 | 241 | 112 |
| regrasp_tracked_endpoint | 3 | 2 | 241 | 112 |

The regrasp controls recover NeedlePick and PegTransfer; every controller fails
the BiPegTransfer fault case. Each condition contains three existing source-100
program/scene pairs at seed 4100, not three independent search repetitions.
This is an exposed-case development experiment, not a final benchmark.

New cost: **929 physical steps, 432 public queries, zero model calls**.
Aggregate steps include failures and are accounting, not efficiency comparisons.
The combined new arm and fixed regrasp share five successful cases, with exactly
191 steps and 82 queries each. Target refresh alone loses the two single-arm
recoveries relative to fixed regrasp and saves nothing on their three common
clean successes (103 steps, 51 queries each).

Evidence: [complete audit](final-audit.json),
[actual source/recovery target effects](physical-target-effects.json),
[all native runs](../../runs/recovery-contact-refresh-screen-v1-20261116).

## Actual physical effect

The complete trace analysis finds **two changed endpoint calls**, both in the
BiPegTransfer fault case, one per new controller. Other action arguments remain
unchanged. The updates are actual actions, not unused code branches.

| Whole controller | Endpoint interval | Target shift | Distance to live grasp after endpoint | Reached commanded target |
|---|---|---:|---:|---|
| endpoint | 28–33 | 0 mm | 6.329 mm | Yes |
| tracked_endpoint | 28–34 | 6.321 mm | 0.986 mm | Yes |
| regrasp | 35–41 | 0 mm | 1.379 mm | Yes |
| regrasp_tracked_endpoint | 35–41 | 0.816 mm | 1.224 mm | No |

The first target refresh substantially reduces the live grasp-point error.
The requested point and the live grasp point can still differ after the move,
because the object can move during execution. After the later original jaw
closure, the tracked-endpoint tip is only 0.326 mm from the live grasp point,
yet the public holding flag remains false. Across all four failed dual-arm
continuations, no public call boundary after step 23 shows holding regained.
These records do not certify unobserved contacts between public boundaries.

The regrasp variants have already spent seven steps on the unsuccessful
arm-1 regrasp before their arm-0 endpoint continuation. Their remaining budgets
and physical histories differ from the endpoint-only variants. The table is
therefore a whole-controller comparison, not a matched local causal estimate.

## Decision

Close both new fixed candidates without expanding their seeds or launching a
full benchmark. Geometric arrival did not supply a new recovery capability or
reduce paired-success costs. Preserve the stronger fixed regrasp comparator.
Further synthesis must demonstrate an effective physical grasp and full-task
continuation within the original budget; additional position-only refreshes
are not supported by this screen. No learned method is admitted. Independent
search stability and cross-program transfer remain separate requirements.

## Frozen plan before execution

All **12 applications compile**. The published plan reserves **24 native
attempts and zero model calls**: three source-100 programs, clean/fault pairs,
and four fixed controllers. No outcomes are available at this freeze.

| Controller | Missing-grasp regrasp | Fresh target after failed contact descent |
|---|---|---|
| endpoint | Off | Off |
| tracked_endpoint | Off | On |
| regrasp | On | Off |
| regrasp_tracked_endpoint | On | On |

The source actions, xy binding policy, monitor locations, native 50-step horizon
and step 22–24 fault are unchanged. The new endpoint rule uses existing public
observations only; it adds no state queries and changes no speed, orientation,
tolerance, step cap or stored source variable. When its local contact-descent
association does not apply, the old endpoint remains unchanged.

The [protocol](../../docs/recovery-contact-refresh-screen-v1.md) defines full
runtime and historical baseline parity checks, all cost accounting and a gate
against the stronger fixed regrasp. These are exposed development cases and
hand-written mechanisms, not an independent test or learned contribution.
Three focused rule tests pass. Full robot execution is required before drawing
efficacy conclusions. The [manifest](../../runs/recovery-contact-refresh-screen-v1-20261116/manifest.json)
binds all code, applications, source proofs, limits and the complete schedule.
