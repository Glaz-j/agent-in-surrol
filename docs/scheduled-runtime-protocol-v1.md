# Repeated program replanning and call-budget curves

The old adaptive `periodic` mode was a single fixed takeover milestone. Retain
its results, but do not use it as evidence about repeated periodic inference.
This separate executor implements repeated scheduling without changing any
already running experiment's source identity.

## Shared controller interface

At a consultation, the model calls `manage_program` with `continue` (no code) or
`replace` (1–16 self-contained Python cells for the entire remaining task). Both
periodic and event-based controllers receive identical tool schemas, current
public robot states, recent public primitive results, the unexecuted program and
remaining model-call count. No perturbation label, host checkpoint, expert action
or new seed field is added. Original native task knowledge remains shared.

A replacement discards the old unexecuted tail and is segmented into guarded
blocks. It can be revised at later checkpoints; a consultation does not switch
permanently to online mode. Proposal records identify the previous active plan
hash/index and the next plan hash. The offline candidate validator is reused as
a static-check adapter, not as a false direct-parent lineage claim. The runtime
plan revision chain is the authoritative ancestry.

Methods:

* `fixed`: execute the frozen program, without monitor queries.
* `local_contract`: successor-aware monitor and existing bounded continuation,
  without provider requests.
* `periodic`: consult after each two additional cached-program motion primitives.
  Count moves and gripper operations in the active program, including replacement
  programs; do not count local recovery motions. Atomic compound statements can
  overshoot the interval. Model choice to continue still consumes a call, and
  the next consultation occurs at another interval.
* `trigger_flags`: consult on a simple flag alarm, without local retries.
* `hybrid_contract`: try the same bounded continuation on a successor-aware alarm;
  consult if that continuation is unavailable or its two-intervention allowance
  is exhausted. This is a budget-aware heuristic, not a learned or optimal value
  function.
* `online`: unchanged native Python-tool model control from the initial state,
  without a cached-program fallback. This is a separate full-control reference;
  only the three program-consultation methods share `manage_program`.

After the consultation budget is exhausted, cached modes execute the last active
program. The native online reference stops at its budget, because it has no such
program to fall back on. This difference is part of the compared architectures,
not an uncounted extra model call. All methods share the same native robot API,
50-step horizon, model route, high reasoning and 8192 output-token cap. Generated
replacement programs also pass the conservative candidate checker; native online
code uses its original sandbox. Report this additional restriction explicitly.

Every HTTP attempt and reported input/output/cache token count is retained.
Invalid proposals terminate as algorithm failures with their known cost; no
silent retry or replacement sample is allowed. Provider failures stop for
inspection and unknown usage remains unknown. Per-episode online wall budget is
900 seconds plus a 30-second outer watchdog. No currency estimate is inferred
from token counts.

## Gates and evaluation

Unit tests verify repeated consultations at motion counts 2 and 4, continuation
after call-budget exhaustion, removal of the old tail after replacement,
revision provenance and charged termination of an invalid proposal. Three real
fixed-program clean runs must match native P0 actions. Two local-only BiPeg
strong-attenuation runs must match the previously audited guarded-contract
actions and outcomes before adding provider access.

The first live pilot uses the three tasks, seed 1, strong attenuation, four
methods (`periodic`, `trigger_flags`, `hybrid_contract`, `online`) and call cap 2:
twelve episodes. This checks the actual interface, model route and accounting;
it is not an independent success comparison. Then complete the same four-method
comparison on seeds 1/2 under strong attenuation at caps 1, 2 and 4. The twelve
cap-2/seed-1 pilot results are not silently resampled; reuse those twelve pilot
episodes and run twelve additional seed-2 episodes at cap 2. Zero-call fixed and
local-contract references are also required. These are development curves;
normal-condition and independently chosen confirmation cases remain necessary.

The twelve live pilot episodes are complete and independently audited. At cap
two, periodic consultation solves 3/3 with five calls and five replacements;
flag triggering solves 3/3 with two calls and two replacements; local-first
hybrid solves 3/3 with zero calls and three bounded continuations. Native online
control solves 2/3 with five calls. There are no invalid proposals or provider
failures in this pilot. These small exposed-scene results validate execution
and accounting, not a claim that the hybrid needs no reasoning in general.
The declared cap-1/2/4 matrix and zero-call references are complete; invalid
proposals are retained as algorithm failures, not resampled.

The cap-one grid is now complete: on six strong-attenuation development scenes,
hybrid succeeds 6/6 with zero model calls and six local continuations; periodic
succeeds 5/6 with six calls; flag triggering succeeds 3/6 with five calls; native
online succeeds 0/6 with six calls. The fixed zero-call reference succeeds 3/6.
The local-only reference succeeds 6/6 (four new runs plus two prior exact-action
parity runs). Consequently this slice does not show an incremental benefit from
hybrid model fallback over local-only execution. Native online often spends its
only call on an initial action, so the cap-one result is not a comparison to its
original unrestricted 99/100 benchmark.

Four cap-one program proposals are rejected. Replaying the archived parser gives
two native private-attribute checks (`__name__`) and two conservative checker
rejections of `try/finally`. The latter restriction is specific to program
replacement validation and must be considered when comparing native online and
replacement methods. All four attempts and their token consumption remain in
the denominator. Caps two and four are now also complete.

The final audited grid contains 84 unique episodes on the same six scenes.
Each entry below is successes / six, followed by actual total model calls.

| Method | Cap 1 | Cap 2 | Cap 4 |
|---|---|---|---|
| Periodic consultation | 5/6; 6 calls | 5/6; 10 calls | 6/6; 13 calls |
| Flag-triggered consultation | 3/6; 5 calls | 5/6; 5 calls | 5/6; 5 calls |
| Local-first hybrid | 6/6; 0 calls | 6/6; 0 calls | 6/6; 0 calls |
| Native online | 0/6; 6 calls | 4/6; 11 calls | 4/6; 18 calls |

Zero-call fixed execution succeeds 3/6; local-only execution succeeds 6/6.
Thus these scenes support local recovery, but do not establish an incremental
benefit for the hybrid's model fallback: it is never invoked. The cap-four
periodic arm consumes 227,411 reported tokens, versus 76,535 for flag triggering
and 229,112 for native online. Cached-program construction remains a separate
cost, not a free source of knowledge. See `scheduled-budget-curves.json` for
input/output/cache accounting and all-attempt physical and elapsed costs.
Budget arms use separate model samples. Early termination is not a speed gain,
and proposal-checker failures remain part of the reported outcomes.

A separate generous-budget native reference is declared for the same six
strong-attenuation scenes: 40 calls, unchanged 50-step physical horizon, and the
same 900-second wall budget as the call curves. This prevents interpreting a
one- or four-call truncation as the capability of native online PyRUA with ample
inference. All six cases are retained by task/seed, without selecting outcomes.
It is a supplementary reference, not a resampling of the cap-one/two/four grid.

This supplementary reference is now complete and audited: 4/6 successes with
31 actual model calls, no rejected proposals and no process timeouts. Both
BiPegTransfer cases fail. All six initial scene, observation, intervention and
source-bundle fingerprints match the cap-four reference. The 40-call allowance
does not remove the shared physical horizon or guarantee success. This is still
a six-scene development result, not an independent benchmark estimate.
