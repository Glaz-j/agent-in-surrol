# Native parity preflight for saved versus recomputed height

All **eight native attempts completed successfully**, and all four pairs pass
the [complete parity audit](final-audit.json). Each pair has exactly equal
physical actions, public calls and returned values, final state, task outcome,
physical steps and public query counts. The first rewritten motion also has
equal arguments and public pre-state after the complete common execution
prefix. No invalid executions, unknown costs or retries occurred.

| Source and task | Steps, each variant | Queries, each variant | Boundary step | Steps remaining |
|---|---:|---:|---:|---:|
| 100 PegTransfer | 34 | 4 | 21 | 29 |
| 100 BiPegTransfer | 37 | 12 | 14 | 36 |
| 101 NeedlePick | 31 | 3 | 20 | 30 |
| 101 PegTransfer | 38 | 4 | 21 | 29 |

New cost: **eight native attempts, 280 physical steps, 46 public queries and
zero model calls**. These are four paired normal development scenes, not eight
independent tasks or recovery successes. The inspected boundary is before the
first edited lift; absence of attachment at that point in the normal sequence
does not itself indicate failure.

The [source-input comparison](context-comparison.json) confirms that all four
pairs expose different continuation dependencies despite identical native
states and effective motion arguments: the original reads a saved scalar,
whereas the rewritten version reads its earlier coordinate/scale inputs.
It uses canonical root indices, preserving private names separately for audit.
This establishes a usable controlled contrast, not that the information is
necessary or that different repairs are optimal. No intervention outcome has
been measured. A fixed repair might still solve both sides equally well.

## Frozen design

The frozen [inventory](../../runs/recovery-suffix-pair-parity-v1-20261116/inventory.json)
retains all six development sources. Four source-derived pairs compile: source
100 PegTransfer/BiPegTransfer and source 101 NeedlePick/PegTransfer. The remaining
two have no eligible saved scalar-height expression and stay in the coverage
denominator. Source names and site indices allocate this diagnostic; they are
not deployment-policy inputs.

The [manifest](../../runs/recovery-suffix-pair-parity-v1-20261116/manifest.json)
reserves eight native executions, zero model calls and no retries. Each pair
compares the original program with an otherwise unchanged version that inlines
the saved height expression at its later target-coordinate uses. The complete
source prefix and original finish are retained; no robot or observation call is
added. Four constructor tests cover input writes, preexisting aliases/views,
numeric substitution, all four real-source compilations and exact restoration.

Complete physical/public traces, task result, final state and the first edited
motion boundary must agree before a pair can be used for an intervention
experiment. No native result was available at the freeze. This stage neither
fits a policy nor establishes recovery benefit, transfer or novelty.

See the [protocol](../../docs/recovery-suffix-pair-parity-v1.md) and
[runner/auditor](../../scripts/run_recovery_suffix_pair_parity.py).
