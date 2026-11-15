# Bounded input-field iteration compatibility revision

The first two Astra requests both returned HTTP 200 but failed the frozen v1
policy validator. That validator accepts loops over `binding['current_roles']`
but rejects equivalent bounded reads through `binding.get('current_roles', [])`.
The prompt permits `get` and input-field iteration. This is an interface
compatibility limitation, not evidence about robot recovery performance.

Retain both original invalid dispositions, raw requests/responses, and all
18,834 reported tokens (two calls). Do not retry, edit, select, or regenerate
either response. Apply the same v2 validator to all four original policies.
The revision permits only list-valued documented fields of an input-binding
iteration variable, accessed through `get` with a literal empty-list default.
It retains the receiver provenance, no-rebinding, output, exhaustion and native
candidate checks. Static normalization is used only for validation; actual
evaluation and compilation use the exact original policy body.

Revalidation allocates zero model calls and zero native rollouts. It is a
post-generation interface revision and must be reported as such, not as an
original v1 pass. The report retains both branch dispositions and checks every
accepted policy on the ten supplied input states and exhausted budgets, then
compiles it against all three source programs. Acceptance establishes executable
code only. The subsequent native screen has a separately published manifest.
