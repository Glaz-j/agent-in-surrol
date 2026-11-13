# V3 remaining final-return rejection

The remaining rejection in the [all-proposal static comparison](all-rejections-static-crosscheck-001.md) is a final-statement format restriction. It is not evidence that the generated function falls through without returning a value.

For `order1/fixed/stage2`, candidate `o1_fixed_s2_empty_jaw_repair` contains version `empty_jaw_budgeted_repair_s2`. Its last top-level statement is an exhaustive `if` / `elif` / `else`; every normal branch ends in a nonempty return. The body contains nine return statements. The validator in `repro/skill_groups/versions.py` instead requires the last top-level AST node itself to be a nonempty `Return`, and therefore rejects the body before downstream compilation.

The original model request says: “Finish the body with an explicit return. Do not return a wrapper tuple around the native object.” Thus, the rejection reflects the implementation's syntactic interpretation of an instruction present in the request. Reporting it as a missing return or as a demonstrated physical failure would overstate the evidence.

A diagnostic in-memory copy with an unreachable `return original(args)` suffix passes the same version validator. The original body, response, rejection, selected plans, and charged costs remain unchanged. No model request or robot execution was made. This check does not establish return-type correctness, public-field validity, successful full compilation, or manipulation performance; other checks could still reject the candidate.

The accompanying [JSON record](remaining-return-contract-001.json) pins the request, response, original result, validator, and checker bytes. The [checker source archive](remaining-return-contract-001.py.txt) includes positive and negative controls for its conservative terminal-branch analysis. The active experiments retain their frozen validators and protocols.
