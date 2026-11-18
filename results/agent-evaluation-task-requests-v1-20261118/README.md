# Where the model requests differ

Figure 1 compares all five interfaces on the same ten normal scenes per task at requested high effort. Its right panel sums the direct-minus-PyRUA differences on those scenes. All 100 direct and 100 PyRUA attempts completed. Counting every model request through finish, PyRUA used fewer in 73 pairs and the same number in 27. This task breakdown and the trace selection are post-hoc descriptions of the registered comparison.

| Task (10 paired scenes) | Direct requests | PyRUA requests | Saved |
|---|---:|---:|---:|
| NeedleReach | 30 | 30 | 0 |
| NeedlePick | 75 | 40 | 35 |
| GauzeRetrieve | 79 | 40 | 39 |
| PegTransfer | 87 | 51 | 36 |
| NeedleRegrasp | 119 | 60 | 59 |
| BiPegTransfer | 177 | 86 | 91 |
| ECMReach | 30 | 20 | 10 |
| MisOrient | 32 | 30 | 2 |
| StaticTrack | 24 | 20 | 4 |
| ActiveTrack | 27 | 20 | 7 |
| **All scenes** | **680** | **397** | **283** |

[Figure 1](task_requests.png) · [Per-scene counts and paired trace](profile.json) · [Artifact hashes](manifest.json).

## How the example was chosen

The BiPegTransfer differences range from 7 to 10 requests with a median of 9.5. Among the closest observed differences, the lowest scene seed is 871001 (gap 10). The [batch 018 archive](../agent-evaluation-formal-v1-20261117/batches/batch_018_B0/archive.json) identifies the raw evidence. The profile contains all response tool calls in order, including code and arguments, and the executed primitive call sequence from each episode's calls.jsonl.

| Phase | Direct request IDs | PyRUA request IDs | Difference |
|---|---|---|---:|
| Initial state reads and approach | 1–3 | 1–2 | 1 |
| Descend, grasp, lift and inspect | 4–7 | 3 | 3 |
| Carry to handoff and inspect | 8–9 | 4 | 1 |
| Receiver approach, closure and donor release | 10–13 | 5 | 3 |
| Donor retreat and goal transport | 14–16 | 6 | 2 |
| Release and protocol finish | 17–18 | 7–8 | 0 |

The stage boundaries are a human alignment of these two successful programs. The agents used different motion parameters. Both issued the same twelve state-changing primitives in order and reached the endpoint at simulator step 39. Direct tools made five state reads; PyRUA made twelve.

## Offline reproduction

From the repository root, run the following command with NumPy and Matplotlib. Choose an unused output directory.

~~~bash
python scripts/describe_agent_evaluation_task_requests.py \
  --analysis results/agent-evaluation-analysis-2700-v1-20261118/analysis.json \
  --release results/agent-evaluation-formal-v1-20261117 \
  --out NEW_TASK_REQUEST_PROFILE
~~~
