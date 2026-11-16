# Ten-task development coverage, revision 2

Five required methods × ten SurRoL tasks × previously exposed seed 0 × high
effort = 50 development episodes. The earlier five-episode slice remains intact;
this phase brings the maximum cumulative development attempts to 55 of 150.
No formal test scene is opened. Methods are shuffled within each task using the
frozen order seed 2026111702. All attempts are retained regardless of success.

The substantive revision is ReAct's explicit `think` tool. It follows the
[official ALFWorld interaction](https://github.com/ysymyth/ReAct/blob/6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9/alfworld.ipynb):
a thought action yields `OK.` and does not change the robot or expose state.
The prompt requests a concise initial plan and sparse subsequent updates.
Thinking and acting may share a model response; there is no mandatory extra
model round per physical action. Raw thought actions and costs are recorded.
This is an Astra/JSON-tool adaptation, not the original model/environment score.

The other four method contracts and all shared task knowledge remain unchanged.
The one-scene revision-1 result is not overwritten or folded into a test score.
Ten offline mechanism/accounting contracts pass, including think+move+finish in
one allowed response without an extra observation or simulator step.

Each episode retains a 100-request/900-second budget and a 960-second outer
process watchdog. The phase has at most 5,000 client requests, a 2-hour execution
window, and a 5,000,000-reported-total-token stop threshold checked after each
episode. Do not start another episode without its full watchdog time remaining.
The token threshold may be exceeded by the last episode; it is not an upstream
hard cap. Infrastructure faults or unknown usage stop the phase. Task and
generated-program failures remain legitimate outcomes and do not remove methods.

After coverage, inspect ReAct think compliance, actual CaP helper usage,
cross-method information/initial-state identity, failures, and measured costs.
Use those data to set bounded formal batches, not to omit weak methods.

Status before dispatch: protocol frozen; no revision-2 episodes yet executed.
