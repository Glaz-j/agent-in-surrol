# Correct identifier-only schema constraints before testing refinement

The first refinement's frozen wire requests accidentally applied the identifier
regular expression and 40-character maximum to every string field, including
the Python body and monitor. The constructor deep-copied a schema whose fields
shared one dictionary; deepcopy preserved those internal aliases. Both returned
short labels instead of executable programs. The complete failed-contract audit
retains **two model calls and 47,478 tokens**, with no native attempts. These are
request-construction failures, not evidence about physical recovery or feedback.

V2 independently copies each property before constraining only `id`. Before
freezing or sending, compare each corrected request with its failed predecessor:
messages, model settings and every field outside `tools` must be exactly equal.
Within the tools schema, only removal of `pattern` and `maxLength` from non-id
fields is allowed. Unit tests validate long multiline Python and prose against
the serialized JSON schema, reject overlong identifiers, and check alias isolation.
The native checker, runtime and scientific evaluation rules are unchanged.

Reserve one new Astra/high/8192 request per branch, with no retries. Count the
failed-contract requests alongside the original synthesis and these corrected
requests. No returned code is manually edited; no placeholder is treated as a
program or retrospectively accepted. Both branches retain precisely their frozen
first-round code/compiler history; only matched receives physical outcomes.

The complete 48-slot schedule and expansion gate from the
[refinement protocol](recovery-grasp-refinement-v1.md) still apply: all four
proposals, generated/fixed predicates, three tasks and clean/fault cases. Run
only compiled applications and record every unsupported slot. Transfer requires
complete valid coverage, no regression relative to regrasp+xy, and additional
completion or qualifying common-success cost reduction. Discovery stability,
new-source transfer, ten-task final evaluation and novelty remain unproven.
