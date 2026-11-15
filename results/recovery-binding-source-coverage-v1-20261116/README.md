# Existing-source coverage of the binding interface

A read-only scan covers all **30 existing source programs**: three recorded
generations for each of ten tasks. It performs no native executions or model
calls and reads no rollout outcomes. This is compatibility evidence on exposed
sources, not an unseen-program transfer result.

| Static result | Programs |
|---|---:|
| Dependency slices accepted | 14 |
| Of those, at least one single-arm proper partial position mask | 11 |
| Slice construction rejected | 7 |
| No refresh sites in the current motion interface | 9 |

The seven rejections are all three GauzeRetrieve sources, ECMReach sources 0/1,
and NeedleRegrasp sources 0/2. The first five contain conditional motion
statements outside the straight-line allocator. The two NeedleRegrasp sources
contain an indexed augmented assignment (`p1[2] += ...`) in an observation
dependency slice. No unsupported program was silently changed or removed.

The nine programs without sites are the three generations of ActiveTrack,
MisOrient and StaticTrack. Their control calls are outside the current
`move_to`/`move_to_both` binding interface. An empty site set is not successful
compilation of an effective recovery controller.

Acceptance here means only that static dependency planning and independent
shadow-slice validation succeed. It does not check every downstream candidate
compiler restriction, native execution or whether a changed position is stale.
The eleven nonempty partial masks do not establish eleven useful recoveries.

## Implication for transfer

The current straight-line interface is adequate for testing the three exposed
development programs, but cannot support a ten-task generality claim. Before
broader deployment, support executed conditional paths and independently owned
numeric augmented assignments explicitly, with retained source/control-flow
semantics. Camera controls need a separate justified observation/action mapping.
Report unchanged fallbacks as fallbacks, not repaired programs.

The next learned-repair evaluation needs newly generated programs. Reusing
these already inspected thirty programs or merely renaming their variables
does not create an unseen-source test set. Source-interface coverage and
successful transfer are separate requirements.

Evidence: [hashed inventory](inventory.json),
[analysis](../../scripts/analyze_binding_source_coverage.py).
