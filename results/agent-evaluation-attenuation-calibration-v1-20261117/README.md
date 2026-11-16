# Action-attenuation calibration: preregistered protocol

This is preparation for required evaluation panel B2, not an agent comparison.
The protocol is frozen before its first simulator execution. No model is called.

- Ten native SurRoL tasks, development seeds 0 and 1, gains 1.0, 0.75 and 0.5: **60 reference-controller executions**, with no additional search.
- The controller is each official task's `get_oracle_action`, evaluated on its current simulator observation. This privileged reference is used only to check feasibility, never included in the agent ranking.
- Each execution has the native 50-step horizon, or 500 for ActiveTrack, and a 120-second outer process deadline.
- Attenuation applies during the first 12 simulator steps, or 120 for ActiveTrack. Its start and duration do not depend on an agent's decisions, model calls, or success.
- For PSM tasks, only Cartesian translation is attenuated. Gripper and rotation commands are unchanged. MisOrient attenuates roll; other ECM tasks attenuate their three native control channels.
- Requested and applied commands are retained. A task must have an actually changed command, not merely enter the intervention window.

## Selection rule

Prefer gain 0.5; otherwise consider 0.75. A gain qualifies only when all ten tasks have at least one seed on which both clean and perturbed reference executions succeed, every task has an altered command, and the perturbed total has at most two fewer successes than the clean total across 20 scenes.

The rule establishes limited development-scene feasibility, not a guarantee of solvability for every test scene. If neither gain qualifies, the calibration is reported as incomplete. It is not adjusted after viewing formal agent scores.

Only after committing and pushing the protocol and exact source bytes:

```bash
python -m repro.agent_evaluation_panels.calibrate run \
  --protocol results/agent-evaluation-attenuation-calibration-v1-20261117/protocol.json \
  --out runs/agent-evaluation-attenuation-calibration-v1-20261117
```

Run after the live agent development batch to avoid concurrent rendering affecting its latency measurements. Store all attempts, process outcomes, actions and final states. A host/process error stops this batch; an ordinary reference-controller failure remains in the calibration totals.

## Companion language panel

`repro/agent_evaluation_panels/language.py` contains two fixed equivalent phrasings per task. The formal manifest will assign exactly one to each of the 100 scenes, with the same assignment across methods. Only the task-language field changes; task IDs, shared task knowledge and geometry remain. Consequently B1 tests robustness to phrasing within this interface, not instruction grounding without task identity or geometry.

## Validation before execution

Four offline tests check channel preservation, window boundaries, instruction-only changes and the calibration selection rule, including missing records and unexposed tasks. No formal test scene was instantiated to prepare this protocol.
