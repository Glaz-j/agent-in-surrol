# Native parity preflight for saved versus recomputed height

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
experiment. No native result is available at this freeze. This stage neither
fits a policy nor establishes recovery benefit, transfer or novelty.

See the [protocol](../../docs/recovery-suffix-pair-parity-v1.md) and
[runner/auditor](../../scripts/run_recovery_suffix_pair_parity.py).
