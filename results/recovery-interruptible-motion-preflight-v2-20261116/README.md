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
