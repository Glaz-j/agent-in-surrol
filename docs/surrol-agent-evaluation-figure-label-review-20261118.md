# Completion-label review (2026-11-18)

The figure generator now labels cross-task outcomes as **benchmark completion**
and labels the completion-time curve as the fraction of attempts completed.
The [frozen scoring contract](../results/agent-evaluation-score-contract-v1-20261118/README.md)
distinguishes nine upstream success events from ActiveTrack's adapter-defined
fixed-horizon survival rule. No score, endpoint time, denominator, curve,
statistical comparison or experimental agent changes.

The change is limited to two string literals. Restoring those literals makes
the previous and updated Python syntax trees identical. A render of the bound
2,000-attempt analysis exported all twelve PDF/SVG/PNG artifacts. Both changed
PNGs were visually inspected: axis labels, legends, ticks and notes remain
readable and unclipped. The other two PNGs are byte-identical to the previously
reviewed four-figure preview. The current working PDF and its public figure
snapshot were not regenerated; final figures will use the corrected labels.

| Bound item | SHA256 |
|---|---|
| plot source | `0b60ad3ab2f32c03ea10837cc60a8f49d1d20af0cd0023f6343ab50b9514c0a4` |
| analysis snapshot | `f29a7f6aee88dab39834a4fcbd586e56e8c51533c5f8b407486e83978dbdc279` |
| reviewed success/resources PNG | `55db6a2569acb70f0f21d0ce62f8ade96424685a7bf9764006ddff3af86e4160` |
| reviewed completion-time PNG | `5e7ab9ba1d22c996a52d7a6b34521209382e051f0a794ce7a1d19f374d22b1eb` |

No model calls or environment executions were added. This is a terminology and layout check, not a new statistical result.
