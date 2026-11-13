# Static cross-check of V3 proposal rejection 023

The settled proposal at `search/order2/fixed/stage2/proposal` was rejected by
the frozen V3 validator with `not a public Gripper field: rot_kind`. The same
submitted population was compiled using the frozen suite compiler and the
already implemented reachability-aware compiler. The public native candidate
checker was unchanged.

| Candidate | Compilation combinations | Frozen V3 accepted | Corrected compiler accepted |
|---|---:|---:|---:|
| `o2_fixed_s2_contact_refresh` | 12 | 12 | 12 |
| `o2_fixed_s2_verified_regrasp` | 12 | 2 | 12 |
| Total | 24 | 14 | 24 |

Each combination is a candidate, one of six source programs, and a fixed
selection of one of its two retained versions. Validation checks generated
candidate code, so these counts are not independent skills or robot trials.
The frozen compiler also produced `not a public MovePair field: terminated`
in the cross-check. In the submitted regrasp body, the `set_gripper` branch
returns before the later `result.rot_kind` access; this supplies a concrete
example of the reachability distinction.

This evidence establishes different static acceptance for the same input. It
does not establish task success, transfer, or an improvement in final study
performance. The running V3 experiment keeps its original rejected proposal,
costs and selection history. V4 and V5 already use the corrected compiler;
this inspection does not change any running implementation.

The [publication record](rejection-023-publication.json) binds 15 input files,
including the request, response, sealed claim and receipt. The single rejected
request records 21,729 tokens and one HTTP attempt. The cross-check itself
uses zero additional model requests and zero native robot executions. This
is not a full native, learning-prefix or final-study audit.

The [complete rows](rejection-023-static-crosscheck.json) preserve both compiler
outcomes and implementation hashes. The [archived script](rejection-023-static-check.py.txt)
can be replayed in a clean checkout with the compatible native environment:

```bash
mkdir -p _internal
cp results/skill-group-continual-v3-20261113/rejection-023-static-check.py.txt _internal/check_v3_rejection_023.py
python _internal/check_v3_rejection_023.py
```

The script creates `_internal/v3-rejection-023-crosscheck.json` exclusively;
an existing output is not overwritten. Preserve the pinned input and compiler
versions when comparing its output with the archived report.
