# Complete fixed-control compilation: 25 of 30 combinations supported

All five fixed controls compile and pass the native candidate checker on five
of the six new source programs. Source 101 BiPegTransfer is rejected in all five
arms for its observation-dependent refresh recipe at statement 22. The original
source remains unchanged and has passed native original replay.

The five controls are no binding update (with shared simple physical recovery),
corrected direct-position refresh, corrected xy refresh, full refresh and
open-jaw refresh. Every source/control combination is included in the
[sealed report](report.json), including all five rejections. No generated
candidate was admitted or silently substituted.

This inventory performed **30 compilation checks, zero native attempts and
zero model calls**. Compilation is not runtime validation. The subsequent
[62-attempt fixed-rule screen](../../docs/recovery-fresh-source-screen-v1.md)
will evaluate normal and shifted conditions, retaining unsupported cases in
the denominator. These are development sources and scenes.
