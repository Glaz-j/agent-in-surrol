# Early-yield ablation on the complete development cohort

## Question and frozen intervention

The complete fixed progress wrapper succeeds on 38/48 development cases,
compared with direct regrasp's 35/48. All three gains occur in one BiPegTransfer
source program. One follows an identical post-fault prefix; two involve changed
exposure to fixed-time faults. The parent experiment combines early yielding
and identical-target retry suppression. It does not separate these mechanisms.

Remove only the retry-suppression memory before each top-level move. Retain
the exact parent two-step segmentation, 0.5 mm stagnation threshold, paid
holding query, early yield, unchanged source program, fixed regrasp body,
two-repair cap, 50-step horizon, speeds and rotation/both-arm fallbacks. An
identical retry now performs native motion; if it also stalls while holding,
it pays for a fresh observation and may yield after two steps. No zero-step
return may be synthesized from the previous stopped target.

This is a one-component removal, not a two-by-two factorial: suppression needs
a previous early-stop witness, so suppression without any stopping mechanism
is not an independently defined treatment. It is also not learned recovery.

## Cases and accounting

Use all 48 existing cases unchanged: six native source programs, two scene seeds
52000 and 52001, clean and three-step jaw-open windows at steps 14, 22 and 30.
They form six physical task/scene clusters and twelve program/scene pairs.
All successes, failures, inactive faults and runtime problems remain reported.
Reserve 48 new native attempts and zero model calls. No automatic retries.
Reuse the completed direct-regrasp and full-progress outcomes without charging
them as new execution. Retain all inherited discovery and qualification costs.

The controller cannot read task identity, seed, evaluator success, fault timing
or private simulator information. Native action records and host fault witnesses
are for offline audit only. Final reserved evaluation scenes remain untouched.

## Audit and interpretation

Preparation requires the complete 48-case full-progress proof and every bound
raw input to match. Freeze implementation, source applications and this protocol
before execution, and publish the manifest before launching the worker.

Use the same verified native worker factory. Reconstruct every ablated decision
from actual paid public observations and Move returns; require exact journal
equality and zero repeated-target suppression events. Require equal initial
scenes and equal physical actions to direct regrasp through the first early
yield. If no yield occurs, require full action and final-state parity. Account
for all paid queries, physical steps, failures and unknown costs.

Report full-denominator outcome comparisons against **both** direct regrasp
and full progress control, with condition totals, every gain/regression and
joint-success costs. Keep the same 10% efficiency threshold; shorter failures
are not efficiency gains. Trace how fixed-clock fault exposure changes before
attributing a success to recovery. This experiment measures the marginal
effect of suppressing repeats conditional on early yielding on this exposed
development grid; it establishes neither stage-matched robustness nor transfer.

If early yielding alone matches full progress, prefer the simpler execution
interface as a comparator. If it loses completion, retain the full comparator
and characterize which continuation failed. Either outcome informs the search
space for automatic recovery discovery; neither admits a learned method.

Run `scripts/run_yield_only_control.py --out RUN_DIR` with `--prepare`, `--run`,
or `--audit REPORT_PATH`. Preserve every attempt and freeze future modifications
under new experiment versions.
