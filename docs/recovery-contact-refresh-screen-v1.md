# Failed contact-target refresh: fixed 2-by-2 screen

The workspace observation reproduced a failed arm-1 descent with EEF command
clipping. The existing xy endpoint trace separately shows the receiving arm
descending to an old grasp point, ending 6.329 mm from the current grasp point.
This prospective screen tests a concrete physical alternative; it does not
claim that clipping is the only cause or use private workspace observations as
policy input. The source cases and failures have already been exposed.

Use all three source-100 programs (NeedlePick, PegTransfer, BiPegTransfer), each
at its existing seed 4100, with clean and the unchanged step 22–24 fault. Four
fixed controllers form 24 planned native attempts:

| Controller | Missing-grasp regrasp | Refresh failed contact target |
|---|---|---|
| endpoint | No | No |
| tracked_endpoint | No | Yes |
| regrasp | Yes | No |
| regrasp_tracked_endpoint | Yes | Yes |

All share the existing xy binding policy, source actions, monitor sites, native
50-step horizon and maximum two recovery invocations. Regrasp uses the exact
0.5-mm contact-tolerance body. With it disabled, the missing-grasp predicate
does not trigger, and only failed endpoint continuation remains.

The new rule changes only the endpoint branch, after an unsuccessful source
move: if the jaw command is open, the arm is not holding, the previous
observation belongs to this arm, the commanded target is below the move's
starting tip and within one native maximum action distance (10 mm) of the
previous grasp point, continue toward the current public grasp point.
Otherwise retain the old endpoint. Do not change yaw, pitch, tolerance, speed,
step cap, stored source variables or other-arm actions. No extra observations
are inserted by this rule; it uses the already supplied previous/current State.
This heuristic association can be wrong; failed trials and regressions count.

Use the existing six-step endpoint cap and fourteen-step regrasp cap. Entire
episodes, failed attempts and sensing costs count. No model calls, retries,
fault edits, hand-picked omissions or within-run revisions. Compile all twelve
applications before reserving and publishing the complete 24-attempt plan.
Reject compilation rather than silently substituting a program.

The final audit must reconstruct every application and every native attempt,
verify fault/accounting/runtime traces, measure physical recoveries and full
completion, and require both baseline arms to reproduce their historical full
actions, public traces (excluding wall time), final states, steps, queries and
success. The new arms must preserve their corresponding baseline's clean trace
in this pilot; a departure remains recorded and blocks the expansion gate.
Report all four cells, including interactions between regrasp and refresh;
whole-controller results do not isolate a matched local causal effect.

Only consider a subsequent transfer screen if a new arm has no clean regression
and improves completion over the stronger fixed regrasp on this full six-case
set, or preserves completion while reducing paired-success steps or queries by
at least 10% without increasing the other. Runtime validity, baseline parity
and complete accounting are required. Success in only BiPegTransfer while
losing the single-arm recoveries is not an overall advancement. This fixed
screen does not admit a learned method to the final benchmark. If its factorial
cells motivate learning applicability, that requires separate frozen labels,
unseen programs/scenes and independent search repetitions.
