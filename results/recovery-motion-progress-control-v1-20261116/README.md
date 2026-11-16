# Complete fixed progress-control development screen

The corrected motion-segmentation preflight has passed all 48 native parity
checks. This screen keeps the full six-program / two-scene / four-condition
case grid and compares a fixed stagnation-aware wrapper with direct fixed
regrasp. Budget: 48 new native attempts, zero model calls, no automatic retries.

An unfinished closed-jaw two-step translation with <=0.5 mm net tip movement
causes one paid State query. Holding permits an early yield. An identical
immediate retry before another physical command returns zero steps. The complete
native-call journal allows every query, yield and repeat decision to be replayed;
no local-stop count is treated as a whole-task recovery success.

All **48/48 native attempts are valid**. Success rises from **35/48 to 38/48**,
with three gains and no regressions on this development grid. Normal cases stay
12/12. This is a fixed comparator result, not automatic recovery discovery or
independent program transfer. The grid contains six physical task/scene clusters
and twelve program/scene pairs; it is not 48 independent initial scenes.

| Condition | Direct regrasp | Progress wrapper |
|---|---:|---:|
| Clean | 12/12 | 12/12 |
| Fault at step 14 | 9/12 | 10/12 |
| Fault at step 22 | 8/12 | 8/12 |
| Fault at step 30 | 6/12 | 8/12 |
| Total | 35/48 | 38/48 |

The new run consumes **2,018 physical steps, 631 paid queries, zero model calls**,
with no unknown costs and no retries. The inherited direct-regrasp comparator
uses 2,050 steps and 609 queries. On the 35 jointly successful cases, steps are
1,384 versus 1,400 (1.14% fewer) and queries 408 versus 406 (0.49% more). It does
not pass the 10% efficiency gate. New completions without regressions pass the
fixed-controller development gate only; no learned method is admitted.

## What changed physically

All eight additional holding probes occur in source-101 BiPegTransfer. Six
early stops and six zero-step repeat returns occur in six cases. Five of those
cases finish successfully, but only three are new successes; two already
succeeded, and one still fails. The other two probes find no holding and do not
stop motion. Native query totals include both these probes and all downstream
queries; the eight probes are not the net query difference between controllers.

- **Seed 52000 / fault14:** the action prefix is identical through step 33,
  after the entire fault window. The held-object move yields at 33 and its
  immediate endpoint retry is suppressed. The baseline continues that move to
  35 and retries to 41. The candidate completes the handoff, transport and
  release by step 50; the baseline exhausts the horizon during handoff. This
  supports a post-fault continuation benefit of the combined fixed wrapper.
- **Seeds 52000 and 52001 / fault30:** both candidates first yield at step 24,
  before the fault window. At step 30 the candidate is closing arm 0 for handoff,
  whereas the baseline is still retrying arm 1's motion. Both record arm 1
  holding loss at 30, but the candidate's arm 0 subsequently holds the object.
  The fault changes one candidate command versus two baseline commands. These
  gains include changed exposure to a fixed-clock disturbance; they do not
  establish recovery under a stage-matched fault.

All three gains are from **one source program**, across two physical scenes.
The present experiment combines early yielding and repeat suppression; it does
not separate their causal effects. The [complete 48-case timeline analysis](outcome-mechanisms.json)
retains every physical interval, per-step fault exposure and all ten remaining
failures. It validates shared arm clocks and binds both full raw evidence sets.
No native attempts or model calls were added by that analysis.

## Validation and next decision

The [final audit](final-audit.json) verifies every decision by replay from public
native evidence, identical initial scenes, identical actions through first stop,
and unchanged full physical behavior in cases without a stop. It binds all
1,707 run files. Four controller tests, three decision-replay tests and the
qualified-worker wiring test passed in the pinned native environment; three new
timeline/fault-accounting tests also pass.

Retain this as a stronger fixed baseline. Next mechanisms must show improvement
beyond it and distinguish post-fault recovery from changed fault timing. The
reserved final evaluation seeds remain unused. Original source-generation,
failed v1 startup, v2 transparency qualification and earlier development costs
are inherited and remain in their own ledgers.

[Protocol](../../docs/recovery-motion-progress-control-v1.md) /
[Manifest](../../runs/recovery-motion-progress-control-v1-20261116/manifest.json) /
[Interface qualification](../recovery-interruptible-motion-preflight-v2-20261116/README.md)
