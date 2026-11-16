# Formal evaluation execution protocol

The approved scope remains five methods, three requested Astra efforts and four required panels: **2,700 new formal episodes on 100 underlying scenes**. The [work plan](surrol-agent-evaluation-workplan-v1-20261117.md) defines scope; the [analysis plan](surrol-agent-evaluation-analysis-plan-v1-20261117.md) defines interpretation.

## Readiness evidence

- [Fifty-episode development package](../results/agent-evaluation-development-v2-20261117/findings.md): 48 task successes, 234 model requests, 2,823,557 reported total tokens; all ten tasks and five methods covered. Audited information, initial-state and runtime parity. These are development checks, not formal rankings.
- All ten ReAct episodes exercised an explicit thought action. No development CaP episode requested external helper synthesis; recursive synthesis and its shared budget are covered by offline contract tests, not claimed as observed live behavior in this slice.
- CaP's NeedleRegrasp program ended after reporting an unreachable receiving hover while retaining the donor grasp. CodeAct's BiPegTransfer episode exhausted 50 simulator steps. Both failures remain in the package, without substitution or outcome-driven method edits.
- [Seed audit](../results/agent-evaluation-seed-audit-v1-20261117/README.md): no candidate-interval hits among 128,079 retained metadata files; zero read/parse errors. Candidate seeds 871000–871009 have not been instantiated for this evaluation.
- [Attenuation protocol](../results/agent-evaluation-attenuation-calibration-v1-20261117/README.md): 60 reference-controller executions, gains 1/.75/.5, development seeds 0/1. Formal B2 requires an independently audited qualifying gain.
- The service probe supports the three requested effort configurations; it is not proof of every upstream inference setting.

## Development-to-formal changes

The method prompts, native interfaces, model transport, recursive helper mechanism and five agent implementations remain fixed after development. The episode adapter adds only two condition branches: replace the initial task-language channel for B1, or use the predeclared physical attenuation recorder for B2. The clean path retains its original behavior. The ten original instruction strings were checked against actual recorded native prompts.

Twenty-three offline checks passed after integration: shared context, method contracts, helper accounting, persistent execution effects, provider/unknown-use accounting, raw-evidence validation, intervention channels, calibration selection, complete paired matrix, and failure-preserving continuation. These do not replace the live calibration or the formal episode audit.

## Order and limits

`repro.agent_evaluation_campaign.design` creates the complete matrix without opening any scene. It shuffles scene blocks and rotates configuration order within blocks, balancing serial positions. B1 wording variants are assigned deterministically, equally often within each task, and identically across methods. B3 selects the first two registered seeds before any formal scores are observed.

Each planned batch contains up to 30 episodes and preserves complete scene blocks. There are 91 batches: 50 B0, 17 B1, 17 B2 and 7 B3. The final batches of the latter panels are smaller.

| Limit | Registered value |
|---|---:|
| Requests per episode, all roles combined | 100 |
| Agent time per episode | 900 seconds |
| Owned process deadline per episode | 960 seconds |
| Requested output limit per request | 8,192 tokens; upstream enforcement not assumed |
| Reported token stop per dispatch | 3,000,000, checked after each episode |
| Wall time per dispatch | 7,200 seconds; reserve a full next episode deadline |
| Maximum dispatches per planned batch | 3; continuations cover only unattempted cases |
| Cumulative reported token stop per batch | 9,000,000 |
| Cumulative reported token stop for formal campaign | 300,000,000 |
| Total possible formal client requests | 270,000; not a target |

At the high-effort clean development mean, 2,700 episodes would use about 152.47 million reported tokens. This is a planning reference, not a usage bound, dollar price, or guarantee for the new conditions. The 300-million threshold is a conservative local dispatch stop, not an upstream billing hard cap. Tokens are checked after an episode; an in-flight episode can cross a threshold. Missing usage is explicitly unknown.

## Dispatch and continuation

Before freezing, the formal protocol builder re-audits the full development and calibration evidence, verifies the seed inventory archive and records all prerequisite hashes. It then freezes case IDs, full order, source/assets, interface semantics and budgets. The exact protocol and implementation must be committed and pushed before the dispatcher accepts them.

Run from the configured WSL environment:

```bash
python scripts/run_with_local_proxy.py repro.agent_evaluation_campaign.runner \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --out runs/agent-evaluation-formal-v1-20261117 --batch-index 0
```

The command is usable only after the prerequisite audits and formal freeze exist. It does not create or infer a protocol.

- Ordinary task failures remain in the result set and do not stop the batch.
- Provider/host failures, unknown usage and outer timeouts stop the dispatch. Review the failure and service state before explicitly acknowledging continuation.
- Continuation advances to the next unattempted case. A failed attempt is never replaced, even when a diagnostic rerun might succeed.
- Each dispatch links to the preceding summary digest. Existing result/accounting changes, missing terminal receipts, duplicate case directories and attempts to rerun a completed batch are rejected.
- A Linux advisory lock prevents concurrent dispatchers for the same campaign. A leftover lock file alone is not considered proof of a live process.
- Budget stops do not authorize silently resetting the cumulative budget. Reaching the registered batch/campaign ceiling leaves the remaining work incomplete and requires an explicit protocol revision before more resource use.
- Record UTC process start/end, actual wall durations, client receipts and native physical completion. No new cross-episode memory or prompt adaptation is introduced during testing.

After each batch, audit receipts and pairing, publish its evidence and update the progress ledger. Only after the full required matrix is accounted for should the paper's main tables and conclusions be finalized. Infrastructure failures and unattempted cases must be visible rather than hidden behind an apparently complete denominator.
