# Paired cells / primitive function tools

This new protocol reuses the pinned, unchanged `run_openai_agent`, SurRoL
backends, public robot methods, ledger and success predicates. `primitive_tools`
is an explicit method/property tool interface, not the native `program` arm and
not a claim to replicate the entire RPent runtime.

The pilot is all ten tasks, seed 0, with cells then primitive tools for each
task/seed. The planner budget is **40 valid model replies**, including finish and
text-only replies. All tools in the final allowed reply run before the next
request is refused. HTTP retries, interface calls, primitive calls and simulator
steps are separate counters. This differs from the earlier experiment's 40
non-finish interface calls. Both conditions request high reasoning, 8192 output
tokens, `tool_choice=required`, no nudges, pure feedback and on-demand images.

Both conditions retain the legacy adapter's exact state, expert knowledge and
task-specific targeting hints. This is an interface comparison within that
information condition. The versioned `surrol-text-v2` layer corrects the two
audited BiPegTransfer statements identically in both prompts; physics and
primitives are unchanged. It also updates stale ECM camera and unpinned-trajectory
prose to match this condition. ActiveTrack success still means surviving all 500
steps. During host boot only, seed(None) is redirected to the recorded trajectory
seed. Full target paths, physics scene, raw initial observations and first frames
are hashed outside the policy workspace; mismatches disqualify the pair.

`images=none` in the reusable toolkit means no automatic/show-request images;
explicit display remains available. It is not a strict no-image ablation. The
production pilot fixes on-demand images. Shared full API documentation appears
once; tool schemas use short descriptions rather than duplicate method prose.

Every episode runs in a fresh WSL process session. The outer watchdog terminates
and reaps it after its wall budget plus startup grace, including Python code that
never calls another primitive. Native runtime timeouts are additionally recorded.
Only an explicit terminal execution record permits a cell to be considered
finished. Resume never replaces a completed failure or infers safety from a
missing PID. The planned denominator remains fixed, including missing episodes.

The result includes actual returned model fields for each response (missing
fields remain null), token usage when provided, prompt/schema hashes, accounting,
initial fingerprints and the backend verdict. Dollar cost is unset because no
provider tariff is assumed. `fake` outputs are no-provider plumbing checks,
never model performance measurements.

From the repository in the configured Linux Python environment:

```bash
python -m repro.paired.suite --out runs/paired-pilot --plan-only
python -m repro.paired.suite --out _internal/paired-fake --fake
# A separately reviewed provider run; credentials stay in environment variables.
python scripts/run_with_local_proxy.py repro.paired.suite --out runs/paired-pilot \
  --run --resume --base-url http://127.0.0.1:18317/v1
```

The manifest freezes configuration, source identity and planned cells. A result
commit does not by itself invalidate resume. Do not mix fake and provider runs
in one output directory. Source/configuration changes require a new campaign.
