# Completed: all 48 segmentation transparency comparisons pass

Every corrected-worker attempt is valid, and all 48 paired comparisons pass on
initial state, every physical action, final state, outcome, physical/query cost
and coalesced public trace with aggregate Move returns. The frozen source code,
monitor and fixed regrasp body are unchanged.

The 322 original single-arm Move calls include 193 segmented calls, producing
649 native Move chunks. Total cost is exactly the reference: 2,050 physical
steps and 609 public state queries, with 35/48 successes, zero model calls,
zero unknown-cost attempts and no automatic retries. Native primitive counts
and wall time are not equal to the reference and are not claimed to be.

[Complete sealed audit](final-audit.json) binds all 1,707 raw input files.
This qualifies only the declared angle-free single-arm segmentation domain;
explicit rotations and simultaneous-arm calls were delegated intact. It does
not show improved recovery, a learned program or transfer to new tasks.

The next [fixed progress-control protocol](../../docs/recovery-motion-progress-control-v1.md)
will test paid holding probes, early stopping and immediate repeated-target
suppression on all 48 development cases. Its implementation is separate from
this frozen preflight. The [v1 failed startup ledger](../recovery-interruptible-motion-preflight-v1-20261116/README.md)
remains separately published with all 48 invalid/unknown-cost attempts.

## Original corrected-worker freeze record

# Corrected worker: frozen 48-case transparency preflight

The worker now imports the installed native host module directly. All six motion
and trace-coalescing tests plus the complete worker-wiring test pass in the
pinned native environment. The segmentation algorithm, fixed regrasp code,
case grid and parity gate remain unchanged. This version reserves 48 new native
attempts, zero model requests and no automatic retries.

The [v1 startup failure](../recovery-interruptible-motion-preflight-v1-20261116/README.md)
retains its separate 48-invalid-attempt ledger and unknown costs. V2 is not a
replacement of those results. No results exist at this new freeze.

[Protocol](../../docs/recovery-interruptible-motion-preflight-v2.md) /
[Manifest](../../runs/recovery-interruptible-motion-preflight-v2-20261116/manifest.json)
