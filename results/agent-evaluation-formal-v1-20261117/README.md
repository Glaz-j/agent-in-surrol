# Frozen formal evaluation

This protocol defines **2,700 new episodes on 100 scene instances**. It is published before the first formal environment is opened. Results will be released in audited batches; the protocol is not a claim that execution is complete.

**[Audited progress](progress.md)** · [Machine-readable aggregate](aggregate.json). These derived ledgers are updated as immutable batch evidence is published.

| Panel | Instances and configurations | Episodes |
|---|---|---:|
| B0 | 10 tasks × seeds 871000–871009 × five methods × low/medium/high | 1,500 |
| B1 | The same 100 states, one frozen equivalent wording per state, five methods at high | 500 |
| B2 | The same 100 states, fixed action attenuation, five methods at high | 500 |
| B3 | Seeds 871000 and 871001 in every task, two additional fresh generations per method at high | 200 |

Methods are direct tool calling, ReAct, Code as Policies, CodeAct and native online PyRUA-Lean. All use `gpt-6-astra`, fresh conversations and workspaces, the common native task information and public action primitives. The three reasoning levels are requested service configurations; upstream engine internals are not independently proven.

## Prerequisite evidence

- [Development coverage](../agent-evaluation-development-v2-20261117/findings.md): 50 audited episodes, 48 task successes, 234 requests. No method was removed because of its development failure.
- [Seed exposure audit](../agent-evaluation-seed-audit-v1-20261117/README.md): 128,079 retained metadata files checked, zero candidate-interval hits, zero parse errors.
- [Attenuation calibration](../agent-evaluation-attenuation-calibration-v1-20261117/findings.md): 60 reference-controller executions, zero model requests. Clean 20/20; both .75 and .5 gains 19/20. Every task retained at least one paired-successful seed and experienced changed commands. The preregistered preference selected **gain 0.5**.
- [Analysis plan](../../docs/surrol-agent-evaluation-analysis-plan-v1-20261117.md) and [execution limits](../../docs/surrol-agent-evaluation-execution-v1-20261117.md) were specified before formal scores.

B2 attenuates translation for mechanical arms, roll for MisOrient and the native three control channels for the other camera tasks. Mechanical grippers and arm rotation are unchanged. The window is the first 12 simulator steps, or 120 for ActiveTrack. Models are not given a special repair hint. The reference-controller check is development-scene feasibility, not a universal solvability guarantee.

B1 preserves task identity, geometry, API contracts and task knowledge. Its claim concerns equivalent wording within this informative interface, not language grounding without task identity.

## Execution and publication

`protocol.json` contains every case, its order, intervention, source identity, prerequisite digest and budget. It defines 91 batches of up to 30 episodes. Configurations are interleaved within paired scene blocks. Existing attempts are immutable and are not replaced after a failure.

The first dispatch uses:

```bash
python scripts/run_with_local_proxy.py repro.agent_evaluation_campaign.runner \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --out runs/agent-evaluation-formal-v1-20261117 --batch-index 0
```

Use the pinned WSL environment and existing local proxy configuration; credentials are not command-line arguments or published artifacts. Each subsequent batch requires preceding cases to have terminal attempt receipts. Provider/host faults and unknown usage stop the dispatch for review, while ordinary task failures remain in the comparison.

Raw run paths referenced in the protocol are reproducible from the prerequisite evidence archives. Do not mix historical replay results, development episodes or reference-controller calibration into the formal tables. All 2,700 required attempts, their failure status, accounting and data completeness must be accounted for before finalizing the paper.

## Registered source amendment

The [ECM instruction-cache amendment](amendments/README.md) follows a retained
B1 host startup error after completion of B0. It preserves this original
protocol, every attempted case and the full 2,700-case matrix; future cases
carry an explicit source-version receipt. The [operational review](../agent-evaluation-host-review-batch050-v1-20261117/README.md)
records the error, zero-request accounting, non-model validation and
continuation boundary. No failed attempt is replaced.
