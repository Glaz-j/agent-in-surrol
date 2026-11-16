# Frozen fixed progress-control development screen

The corrected motion-segmentation preflight has passed all 48 native parity
checks. This screen keeps the full six-program / two-scene / four-condition
case grid and compares a fixed stagnation-aware wrapper with direct fixed
regrasp. Budget: 48 new native attempts, zero model calls, no automatic retries.

An unfinished closed-jaw two-step translation with <=0.5 mm net tip movement
causes one paid State query. Holding permits an early yield. An identical
immediate retry before another physical command returns zero steps. The complete
native-call journal allows every query, yield and repeat decision to be replayed;
no local-stop count is treated as a whole-task recovery success.

Four controller tests pass on Windows. In the pinned native environment, those
four plus three decision-replay tests and the qualified-worker wiring test all
pass. All actual episodes and costs are still pending at this freeze.

[Protocol](../../docs/recovery-motion-progress-control-v1.md) /
[Manifest](../../runs/recovery-motion-progress-control-v1-20261116/manifest.json) /
[Interface qualification](../recovery-interruptible-motion-preflight-v2-20261116/README.md)
