# Repair static checker v2: scope correction and explicit limits

The `repair-static-v2` checker corrects a host-side validation defect discovered
in the stopped repair-development-v2 campaign. The old checker kept one global
name-to-type table with first-assignment-wins behavior. Independent helper
functions using the same local name `result` consequently contaminated each
other. This falsely rejected the original B2 and B3 submissions as invalid
public API use. Sequential reassignment and module aliases could also hide
invalid accesses.

This was a checker defect, not evidence of a model API hallucination. The
original v2 records, two rejection terminals, B4's then-valid generation and
all three raw-response costs (55,530 total reported tokens) remain unchanged.
There were no new physical candidate evaluations in that campaign. These
diagnostic submissions are not reused by v3: the new protocol starts from P0
with 30 fresh generations.

## What changed

The module scope persists across cells. Each function definition/invocation has
its own lexical scope; defaults retain definition-time values, free names resolve
at invocation, and known helper return values/closures preserve provenance.
Assignments replace the current abstract binding, while aliases retain their
copied value. Branches and loop iterations retain all possible known
Robot/module/result types, even alongside an unknown alternative.

Independent review additionally identified and verified fixes for conditional
`break/continue` states, exception-handler access to intermediate try-body
states, and chained-comparison short circuit. Uncalled/dead source is inspected
on disposable state. Private/host/file/network/case-identity restrictions and
native sandbox audit flags remain enforced. Native session names are protected
in helper signatures, function names, import aliases and exception aliases.

The policy JSON schema and canonical policy hashes are unchanged. The new
implementation identity binds `static_checker_version=repair-static-v2`; the
episode auditor checks that frozen version. An old identity without this field
means v1. Old campaign results require their archived implementation/auditor,
not retroactive reinterpretation by this checker.

## Deliberate compatibility limits

All methods receive the same `STATIC_CHECK_LIMITATIONS` text in their common
generation contract. The checker explicitly rejects:

- Classes, decorated helpers, async functions/await, yield-based helpers,
  known direct/indirect helper recursion, and generator expressions.
- Any `try/finally`, including return/break/continue unwinding; ordinary
  `try/except` remains supported.
- Assignment expressions inside comprehensions; unresolved `*args` or
  `**kwargs` expansion; unsupported statements such as `match`, `except*`,
  `async for` and `async with`.
- More than 100,000 abstract analysis operations, or a loop that does not reach
  a provenance fixed point in 32 iterations.

Use list comprehensions instead of generator expressions. Normal functions,
lambdas, defaults, keyword-only arguments, literal argument unpacking, simple
closures, conditionals, loops, ordinary exception handlers and common eager
comprehensions remain supported.

This bounded analysis is not a Python interpreter, complete security boundary,
or proof against scene memorization. Conditions are not executed; exceptional
paths and loops are conservative and can reject runtime-valid code. External
library callbacks and object/container mutation semantics are not fully
modeled. Native sandboxing, the process watchdog, the frozen evaluator and
independent evidence audit remain necessary. Static acceptance never establishes
execution success or overrides the backend verdict.

## Final regression evidence

No archived candidate, robot simulation, model or provider request was executed.
The archived raw responses were read, their original cell bytes/titles,
finish objects and frozen host context reconstructed, and only the static
checker invoked. No normalized diagnostic candidate was saved.

| Original slot | Final checker result | Meaning |
|---|---|---|
| BiPegTransfer_B2_r0 | accepted | Original same-local-name false rejection corrected |
| BiPegTransfer_B3_r0 | accepted | Original same-local-name false rejection corrected |
| BiPegTransfer_B4_r0 | rejected: generator expression | New explicit v3 compatibility restriction; preserves v2's original valid-generation record |

Raw response SHA256, respectively:

- B2: `26a273918994b1d0c5026eb574b097af3ec80109adce0462f66c449820176697`
- B3: `474f6134e2dbc49d535d680d0ade464c416e0b99aa8fb7ddab83dfaba1e827a5`
- B4: `001d0ebf890d7bc4c6b0ce2f3dc55e48b7425a33bf51b3c034ae82f92eca11a3`

The final candidate tests passed **48 tests**; the combined repair synthetic
suite passed **173 tests** in 10.478 seconds. This includes the original checks
and regressions for scope/argument/default/closure provenance, sequential
reassignment, module aliases, branch/loop/exception exits, ordinary Python errors,
the explicit unsupported syntax and existing forbidden-access controls.
Integration tests in the combined suite use synthetic fixtures/fake robots;
the 48 candidate tests only parse, compile and inspect source.

```sh
cd /mnt/e/so101/project_trials/pyrua-surrol
/home/robotics/projects/pyrua-surrol-compatible-env/bin/python -m unittest tests.test_repair_candidate -q
/home/robotics/projects/pyrua-surrol-compatible-env/bin/python -m unittest discover -s tests -p 'test_repair*.py' -q
```

Final source byte SHA256:

- `repro/repair/candidate.py`: `e48c9550043921026c638aa50567a4ea68ae1dc669045786f42d577abab21d9f`
- `tests/test_repair_candidate.py`: `8a40313e8c582a307acced57c84c248c6c4602d84cd73ff49a2b10e6612e84fe`

Independent review reproduced the original failures and checked the concrete
scope, control-flow and delayed-generator counterexamples using static
synthetic inputs and archived responses. That review is evidence for the
listed regressions, not a proof of complete Python soundness. No claim of final
3/3 acceptance applies: B4 is deliberately rejected by the new contract.
