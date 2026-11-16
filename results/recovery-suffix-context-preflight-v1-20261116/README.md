# Source-only continuation representation preflight

The [current inspection](source-inspection-v3.json) retains all six exposed
native source programs. Five have an existing supported binding-control
application, providing 24 potential boundaries. The sixth remains explicitly
unsupported by that existing compiler. This inspection launches **zero robot
episodes and zero model calls** and admits no learned controller.

The new extractor follows explicit current-value dependencies through copies,
temporary assignments and subsequent rebinding. It also records ordered public
operations, arm selectors, jaw commands and literal step caps. Its policy-facing
features exclude source identifiers, statement indices and numeric coordinates;
private names and locations stay in a separate audit mapping. A cap is an upper
bound supplied by code, not a prediction of the steps needed for success.

| Coverage | Boundaries |
|---|---:|
| Complete supported suffix | 10/24 |
| Explicitly partial suffix | 14/24 |
| Known prefix includes a future physical operation | 20/24 |
| Additional target-binding reads beyond the old direct-use descriptor | 0/24 |

Eight partial suffixes reach conditional control flow; six reach an array
write. Unknown code is never converted into an empty successful continuation.
The supported prefix is syntactic evidence only. Fresh observations can depend
on the physical consequences of earlier actions; the extractor does not model
those implicit dependencies or label values as stale, historical or correct.
The supported expressions assume the native numerical/public-state types used
by these checked sources; this is not a sound analyzer for arbitrary Python
objects with overloaded arithmetic or user-defined `copy` methods.

The zero additional target-read count matters: although unit examples expose
the old direct-use representation's limitation on intermediate copies and
read-before-write assignments, these six real programs do not yet demonstrate
that missing target dependencies explain the recovery failures. Ordered actions,
arm selection and budget information still require a controlled native test.

The [first inspection](source-inspection.json) rejected nested calls, including
ordinary `print(robo.move_to(...))`, at every boundary. Its exact extractor is
retained as [initial-dependencies.py](initial-dependencies.py). The next
[inspection](source-inspection-v2.json) supports nested queries and printed
actions in evaluation order; its extractor is retained as
[nested-call-dependencies.py](nested-call-dependencies.py). The current version
also preserves literal arm selection and step caps and correctly treats native
`set_gripper(close=True)` as a Boolean close command. The same inspection script
and six source programs are used throughout. These are parser preflights, not
independent algorithm experiments or recovered tasks.

Nine tests cover source renaming at all 24 supported boundaries, transitive
copies, overwrite semantics, fresh observations, unknown control flow, mutable
alias writes, call order and native gripper/arm/cap semantics. The prototype is
not yet connected to a recovery runtime or learned decision rule.

Next: [a mechanism pilot that distinguishes program information from physical
state and budget](../../docs/recovery-suffix-mechanism-pilot-v1.md).
