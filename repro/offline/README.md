# Fixed generated-code replay

This baseline freezes complete assistant responses from the independently audited
paired pilot and feeds them to the unchanged native PyRUA parser. It is not RSI or
an optimizer. Generated Python can use the new robot state; subsequent assistant
responses stay fixed and cannot adapt to new feedback. The replay prompt is not a
new planner information condition because the in-memory transport ignores it.

The source rule selects the sole cells / seed-0 attempt for **all ten tasks**, even
when it failed, timed out or produced malformed arguments. The whole true paired
20-episode source campaign must pass the independent audit. No fake integration
run, replacement seed or successful-only subset is accepted. The bundle includes
source evidence, costs, full assistant sequences and an identity covering all
offline modules, paired evaluator sources, auditor dependencies and environment.

Evaluation is confined to development seeds 0–39. Seed 0 is separately labeled as
the seen source scene; seeds 1–39 remain development, not held-out test results.
The default campaign only plans ten seed-0 episodes. Expanding to other development
seeds is explicit. Initial physics, raw observations, images and full ActiveTrack
trajectory hashes are recorded outside policy access. A seed-0 mismatch stops the
episode before policy execution. Native horizons and success predicates do not
change; ActiveTrack still requires all 500 steps without losing the target.

The offline wall budget is independent of the online source budget. Removing
provider latency can alter a timeout result, so this is not a timing reproduction.
Every replay has an outer process watchdog, including for pure Python loops. The
plan denominator includes every failure and missing episode. Unresolved prior
processes are never guessed to be safe to rerun, and terminal attempts are never
replaced on resume.

Evaluation records zero model calls, tokens and HTTP requests. Logical dispatches
through the in-memory transport have their own counter and source-response hash
journal. Those records support an implementation audit; they are not packet
capture evidence. Source generation costs are recorded once per bundle. Selected
cells costs are a subset of the full pilot costs, so they must not be added twice.
Other development work and schema probes are outside those source-pilot costs.
The source finish text may be stale; only the current backend verdict is scored.

After the source pilot is independently audited and the new code is reviewed:

```bash
python -m repro.offline.bundle --suite runs/astra-paired-pilot-20261107 \
  --out results/offline-source/fixed-cells-seed0.json
python -m repro.offline.suite --bundle results/offline-source/fixed-cells-seed0.json \
  --out runs/offline-fixed-dev0-9 --seeds 0-9 --plan-only
# Reuses the immutable plan; no API credentials are needed.
python -m repro.offline.suite --bundle results/offline-source/fixed-cells-seed0.json \
  --out runs/offline-fixed-dev0-9 --seeds 0-9 --run --resume
python -m repro.offline.report --suite runs/offline-fixed-dev0-9 \
  --out results/offline-fixed-dev0-9/report.json
```

The default offline wall budget is 120 seconds with 30 seconds of outer startup
grace. A separate reporter validates the frozen bundle and execution evidence.
Do not freeze real source policies or launch replay before the source audit and
the planned development evaluation have been authorized.
