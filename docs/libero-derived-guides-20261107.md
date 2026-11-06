# Appendix-E-derived LIBERO guides — 2026-11-07

Three reproducible derived operating guides are now available under
`repro/libero_paper_guides/derived/`. They are **not recovered original paper
bytes**, and are not presented as proof of an exact prompt reproduction. The
bounded source search and author-version evidence are in
[the provenance audit](libero-native-prompt-provenance-20261107.md).

This task changed only the new guide package and this new document. It did not
modify RPent, PyRUA, any Python environment, simulator, existing benchmark
implementation or result. The validation launched **zero episodes, zero
simulators and zero model requests**.

## Derivation contract and evidence

The condition is `libero-appendix-e-derived-v1`, based on RPent
`886b3b274d3dd30bbc15615ea512d65ae90bc8b3`. Appendix E describes removing
memory/recipe/audit instructions from prompts and guides while keeping baseline
tool descriptions. It does not publish the exact deleted byte ranges. Our edit
selection is therefore a disclosed interpretation, not an assertion of original
equivalence. [Paper Appendix E](https://arxiv.org/html/2610.01939v2#A5).

The new [builder](../repro/libero_paper_guides/build.py) checks each complete
original raw SHA256 before editing. All 25 edits are deletions of fixed original
spans or exact fragments within those spans. A 188-byte HTML provenance comment
is the only added text in each guide; no operational hint or successful strategy
was added. Unchanged text and line endings are preserved byte-for-byte. The
[manifest](../repro/libero_paper_guides/manifest.json) contains the complete
original/retained text, source line numbers and byte offsets, per-span hashes,
rationale and retained ambiguities. Its SHA256 is
`cb54fe3567b3cc123e77a89e533b947fb211228da2a2b4bfb37b40723ab0f91f`.

| File | Original bytes / raw SHA256 | Derived bytes / raw SHA256 | Edits / removed bytes |
| --- | --- | --- | --- |
| `strict_hybrid_guide.md` | 33794 / `c2984c3e02e04674178346ceff1b7047a8bf8d58ce4f0d244553f3304fe8c3e7` | 30664 / `dec15dda1f25007f219319cd5ce90953f2c9704f4f956b4e83168241348589f3` | 10 / 3318 |
| `pro_hybrid_guide.md` | 26570 / `48792bcf309716d638fdebbb03a93eb4a17e8320a19b8307cf58421e07025f5c` | 22847 / `46bc834a4906772d0eddbea8352d97e6e411b58d00749450e2f2d394403b3475` | 13 / 3911 |
| `env_calibration.md` | 7601 / `65152ed6e2096ee7403f991003b81536a977d836c1160db9e975009bbc938e1a` | 7623 / `3fa52096b56e3520b6bca66b3655bb61fb53b5a80066199233dad10a39766692` | 2 / 166 |

The calibration file grows because its provenance comment is longer than the
deleted citations. Shorter prompts were not the objective. The package's
`.gitattributes` preserves raw bytes across Windows checkouts and Git archives.
`LICENSE` is the unchanged upstream Apache-2.0 text (raw SHA256
`c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4`).

The compact edit index below refers to **original source lines**, not shifted
derived lines. Exact before/retained strings in the manifest are authoritative.

| Source file and lines | Deletion scope |
| --- | --- |
| Strict 25; 183–184; 207–208; 585 | Audit labels/writing clauses; retain failure/stop/finish and no-teleport instructions. |
| Strict 126–142 | Memory reading and file pointers; retain original lines 137–138 and 141–142 giving general grasp judgement and bowl offset. |
| Strict 319; 466–467; 561–562 | External memory identifiers/citations only; retain the existing offset formula, grasp prompting and visual inspection guidance. |
| Strict 521–554 | Audit checklist/schema/export workflow; dedicated safety and primitive sections remain. |
| Strict 587–603 | Seed-0 reference corpus, sibling recipes and that corpus's winning-pattern summary. |
| PRO 18–19; 40; 54; 420–421 | Audit-format/writing clauses; preserve recovery and finish. |
| PRO 193–195; 251–252 | External-memory lookup/citation only; retain frame/localization information. |
| PRO 342–351; 376–404 | Audit/recipe output paths, seed-0 reference instruction and audit JSON workflow. |
| PRO 439–443; 446–455; 459–463 | Memory directory entries, AUTO-MEMORY/seed-0 recipe retrieval, recipe-based expansion item. Other setup entries and ambiguous research-agenda items remain. |
| PRO 484; 498–500 | Quick-reference memory-read and audit/recipe-write steps. |
| Calibration 33–34; 143–144 | External-memory pointer clauses only. |

## Ambiguities retained without optimization

These are unresolved **prompt suitability** questions, not permission to call
the output a byte-exact paper prompt. The current transformation deliberately
does not remove them:

| Original source | Retained material and consequence |
| --- | --- |
| Strict 137–142, 319 | Existing grasp judgement and 4.5-cm bowl offset. These are authored operating knowledge even when adjacent to a memory pointer. |
| Strict 426–452 | A generic within-episode bowl-to-plate procedure called a “recipe”; it is not a saved seed-specific trajectory. |
| Strict 24, 186–198 | Legacy 1200-second budget and automatic-image wording. They may contradict a 7200-second selective-feedback code-arm launch; no precedence note was invented. |
| PRO 53, 421 | Budget-increase advice and “document it.” The latter is not unambiguously an instruction to write an audit file. |
| PRO 464–474 | Cross-seed experimental agenda and generic re-localization advice. It does not itself retrieve a saved recipe. The numbering remains 2–4 after deletion of the seed-0 recipe item. |
| PRO 476–497 | Human setup command using a different model/planner and seed 0, plus one-tool-at-a-time wording. This is a launch example, not a seed-specific successful action sequence; its online suitability is not certified. |
| Calibration 24–28, 135–144 | Task-family frames and task-named empirical operating guidance. Removing this would change supplied knowledge beyond deleting external memory access. |

Generic prohibitions on sibling/recipe coordinates remain. “Memory-blind” in a
Pi0 description is not a memory retrieval instruction. Empty/partial corpus
headings, remaining setup-tree entries and section numbering were not editorially
rewritten. These conservative choices supersede the earlier provenance document's
broader *proposed* deletions; that proposal was not an executed transformation.

## Native routing and static prompt audit

The [offline verifier](../repro/libero_paper_guides/verify_native.py) ran using
the accepted LIBERO Python and pinned PyRUA
`20dbb21e823030077ff4ddd4463cb91e36277515`. It intercepted only `play_episode`
before any episode launch, confirmed the actual CLI passes `guides=True` and
the explicit directory, and called the actual `copy_guides(..., names=())`.
Exactly the three intended files were copied with the hashes above. It then
called the native static prompt builder and verified its guide note.
[Native CLI/episode routing](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/src/pyrualean/play.py#L521),
[native copier](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/src/pyrualean/play.py#L93).

Use `--guides --guides-dir .../repro/libero_paper_guides/derived`, **not the
package root**: a custom directory causes native code to copy all its `*.md`
files. The manifest, source deletions, this host README and audit evidence must
not become policy inputs.

The complete static code prompt (API, knowledge, contract and surrogate card)
and every derived guide were inspected. The surrogate card names the already
known development task `libero_spatial_swap/0/0`, with empty object/image fields;
no real observation or initial scene was read. The 25751-byte code prompt has
SHA256 `469b3cce2a796066e1a3a404b44210e26ca1452859e4a7667ae7f3b7033e02df`.
Native seed disclosure in that card is unchanged; this cleanup does not define a
new seed-blind protocol.

The audit additionally renders **unmodified** RPent hf/local system prompts and
user prompt, and scans robot/shared tool source catalogues, including the shared
memory-boundary suffix. It does not instantiate the runtime toolkit; exploration
reset filtering and actual driver bindings are not executed. These baseline
artifacts are diagnostic evidence, not sanitized launch inputs.

| Surface | Explicit memory-read directive matches | Memory-path/index matches | `recipe`/`audit` matching lines |
| --- | ---: | ---: | ---: |
| Three derived guides combined | 0 | 0 | 6 |
| Native static code prompt | 0 | 0 | 1 |
| Unmodified RPent hf system | 1 | 4 | 14 |
| Unmodified RPent local system | 1 | 8 | 15 |
| Unmodified RPent user | 1 | 1 | 2 |
| Unmodified common tools, with boundary suffix | 0 | 0 | 3 |

These are matching-line counts, not semantic leak rates. All derived/code
surfaces also have zero external `feedback_*` identifier matches, including bare
identifiers without `.md`. Manual broad scanning caught the bare bowl-offset
memory identifier and an embedded full-prompt memory citation; both were deleted
without deleting their operational advice before the final audit. Generic
recipe words/prohibitions remain. Common read/write/finish tools retain their
original recipe/audit descriptions per Appendix E; those descriptions must not
be quietly edited to suppress post-success cost.

The final [machine report](../repro/libero_paper_guides/validation/report.json)
has SHA256 `a6bdc3d25c5f8a98639c61b67f7cc8f8888af7a19d470b4e7d0d1d37646d70dd`.
It binds the guide manifest, verifier, inspected native source hashes, prompt
hashes, per-line scan findings and all retained ambiguities. A second rebuild
produced identical guide bytes, and a changed original source was rejected.
Both builder and verifier reject reusing their write-output directory. No API
or simulator was involved; no success rate or token savings follows from this
check.

## Remaining boundary before a paper-oriented launch

This completes the requested derived-guide artifact and static routing check.
The report intentionally sets `exact_paper_prompt_reproduction=false` and
`ready_for_paper_benchmark=false`. Cleaning guides alone leaves RPent's system
and user memory instructions, and does not settle the retained legacy wording.
A separate named prompt transformation must address those decisions symmetrically
where appropriate without adding manipulation knowledge.

Then inspect actual final Codex system/developer/user messages, MCP tool
descriptions, catalog/base instructions, home/project instructions and accessible
paths using a no-simulator fake endpoint before inference. Bind the real initial
task card/images and episode-local guide reads when episodes are later launched.
Prevent reads of host manifests, original memory, prior runs, source recipes and
unrelated home files; a keyword scan and empty home alone do not prove isolation.
Retain tool calls and whole-episode post-success cost. Those launch checks and
any benchmark are outside this artifact-only task.
