# Correct the inline-observation comparator before model synthesis

The v1 interface's partial comparator required a nonempty list of stored
observation-root dependencies. A directly queried `robo.state().place_point`
has no stored State root, so this extra condition wrongly excluded it. On two
of the ten paired training inputs (clean PegTransfer at seeds 1802/1803), the
original fixed comparator refreshes this binding and the v1 port keeps it.
Its old and fresh numerical values are equal in these cases; physical parity
alone therefore cannot establish equality of the binding rule.

Preserve the complete v1 native evidence and its cost. The new comparator drops
that extra dependency-list requirement. The canonical input interface, native
transport, source actions, observation schedule, generated-policy contract and
coordinate-write implementation remain frozen. An empty observation dependency
list continues to mean no **stored observation root**, not no observation.

Before any model synthesis, compare the corrected body to all ten original
paired control operation lists. Then execute the corrected partial body on the
same six seed-1802 cases: **six additional native attempts, no model calls or
retries**. Require exact actions, semantic queries, final states and results
against the original online partial comparator, and exact selected source-root
masks at every triggered site. All writes must independently replay from the
canonical inputs and match actual before/fresh/after values. The two unchanged
interface controls are supported by the retained v1 execution rather than rerun.

The report includes the original eighteen attempts and this six-attempt
correction separately and in a combined cost total. Passing admits the executable
interface for candidate generation; it establishes neither learned performance
nor transfer. The first generation requests use original audited control edits
as their comparator, including inline observation roots.
