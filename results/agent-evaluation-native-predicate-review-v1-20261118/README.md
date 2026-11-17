# Native BiPegTransfer predicate: source and paired-scene review

This post-run review examines the five registered high-effort attempts on
B2 BiPegTransfer scene 871001. It adds no model calls, simulator executions,
replacement attempts or scoring changes. The full evaluation is still running.

## Native criterion and source identity

The frozen native predicate requires both:

- XY distance below `0.005 * SCALING`.
- Absolute height error below `0.004 * SCALING`.

The predicate does not separately inspect an intermediate handoff sequence,
which arm performed the pickup, or whether a tool-level motion reported reached.
The shared adapter latches the native environment `info.is_success` signal after
each simulator step. In these five sealed final states, `achieved_goal` is the
object base position. End-state completion and intermediate procedure are
therefore distinct properties of the evaluated task.

The four source files match their byte hashes in the original frozen protocol.
Upstream SurRoL is pinned at `a903fa6de40b41e1cad12ddd2d4a6758ec78e817`; its task file is unmodified.

- [Native predicate, lines 77--84](https://github.com/med-air/SurRoL/blob/a903fa6de40b41e1cad12ddd2d4a6758ec78e817/surrol/tasks/peg_transfer_bimanual.py#L77-L84).
- [Object-base goal observation](https://github.com/med-air/SurRoL/blob/a903fa6de40b41e1cad12ddd2d4a6758ec78e817/surrol/tasks/psm_env.py#L406-L445).
- [Native success signal](https://github.com/med-air/SurRoL/blob/a903fa6de40b41e1cad12ddd2d4a6758ec78e817/surrol/gym/surrol_env.py#L104-L110) and [adapter latch](../../repro/code_as_action/surrol_adapter.py#L622-L635).

## Sealed endpoint checks

Distances use released rounded state coordinates in raw simulator units. Here
`SCALING=5`, so the corresponding tolerances are `0.025` for XY and `0.020` for
height. Native full-precision verdicts are retained as authoritative; these
rounded endpoint calculations agree with them in all five cases.

| Method | Steps | XY error | Height error | XY passes | Height passes | Native success |
|---|---:|---:|---:|---|---|---|
| Direct tools | 50 | 0.02232 | 0.06845 | yes | no | no |
| ReAct | 50 | 0.02402 | 0.06797 | yes | no | no |
| CaP | 44 | 0.01037 | 0.01481 | yes | yes | yes |
| CodeAct | 50 | 0.01855 | 0.06797 | yes | no | no |
| Native PyRUA | 50 | 0.03274 | 0.06585 | no | no | no |

All four unsuccessful attempts fail the native height condition. PyRUA also
fails the XY condition. CaP satisfies both conditions. This identifies which
endpoint terms fail; it does not identify the physical reason for placement
failure or establish what more settling time would do. The sampled CaP success
demonstrates a completed policy on the same initial scene and disturbance,
without isolating the effect of any individual parameter.

The [batch failure reviews](../agent-evaluation-formal-v1-20261117/batches/batch_072_B2/cause-review.md)
describe the actual execution branches: the four unsuccessful agents first
miss arm-1 pickup, then acquire with arm 0 directly and attempt release. They
do not perform an established donor-to-receiver handoff. No new intermediate
handoff requirement is imposed after observing these results.

## Files and verification

- [review.json](review.json): frozen source pins, sealed result/state identities, raw coordinates and criterion terms.
- [verification.json](verification.json): successful five-case check and six rejected changed-input counterexamples.
- [verify.py](verify.py): standard-library-only verification against the sealed batch and frozen source files.

After fetching the pinned upstream files with the repository setup procedure,
run from the repository root:

```bash
python results/agent-evaluation-native-predicate-review-v1-20261118/verify.py
```

The verifier checks four source pins, archive/audit identities, all five result
and final-state hashes, shared arm goal views, native verdicts and arithmetic.
Changed source, archive, result, arithmetic, verdict or case coverage is rejected.
It reads archived data without importing or running a simulator. This is a
descriptive review of one paired scene, not an additional benchmark panel.
