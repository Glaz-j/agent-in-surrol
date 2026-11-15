# Four unchanged policies pass bounded-field compatibility validation

The same v2 validator accepts both original Astra responses and all four policy
bodies, including native compilation against each of the three development
programs. The model output bytes remain unchanged. The original two v1
rejections and **18,834 tokens** remain charged; revalidation adds **zero model
calls and zero native executions**.

| Condition / candidate | Mechanism expressed by the returned code | Training inputs matching fixed partial edits |
|---|---|---:|
| Feedback / 0 | Direct grasp/object positions, current target use, known unheld state | 6/10 |
| Feedback / 1 | Planar edits of directly used position-derived targets, preserving height | 0/10 |
| No outcome / 0 | Planar edits of directly sampled position targets | 0/10 |
| No outcome / 1 | Phase-dependent planar/vertical edits, with an additional yaw rule | 0/10 |

Each candidate makes a nonempty edit on six of the ten supplied input states.
Different operation lists do not establish different physical trajectories or
better task completion. These are exposed training inputs, not a transfer set.
This is a post-generation interface correction applied symmetrically, not a
claim that the original frozen v1 pipeline accepted either request.

The next published native screen compares all four candidates against five
fixed controls on all six scheduled development cases. Independent synthesis,
newly generated source-program transfer and final benchmark evaluation remain
outstanding.

[Revalidation audit](final-audit.json) ·
[Unchanged submissions and compiled candidates](../../runs/recovery-binding-policy-revalidation-v2-20261116) ·
[Original generation accounting](../recovery-binding-policy-generation-v1-20261116/README.md) ·
[Native screen protocol](../../docs/recovery-binding-candidate-screen-v1.md)
