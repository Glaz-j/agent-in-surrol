# LIBERO paper prompt and Codex provenance — 2026-11-07

The author's original public release establishes **Codex CLI 0.155.1**, a **945000-token compaction trigger**, and the **direct function-call catalog behavior** more precisely than the paper alone. The three exact sanitized LIBERO guides used for the comparison were **not recovered in the bounded public-history search below**. The stock RPent guides at the recommended revision are not those sanitized files. A locally cleaned copy can support a disclosed reproduction attempt, but cannot be described as recovered original prompt bytes.

This audit read the paper, official repository histories, and the isolated source checkouts. It did not modify any simulator, adapter, runtime, guide, Python environment, or existing benchmark artifact, and did not send a model request or start a simulator. A later, explicit authorization allowed installing only the author's CLI version in a new tools directory; its version/help checks are recorded below. This document supplements the earlier ignored `native-launch-readiness.md` and the committed [environment setup](libero-paper-setup-20261107.md).

## Evidence and version boundaries

The main comparison is **§4.1 in v1** and **§3.4 in v2**; v2 §4.1 concerns RoboDojo. Both versions describe Astra `high`, Codex CLI, frozen Pi0.5 and SAM3 on LIBERO-PRO, shared operating guides, no cross-episode memory, 40 model calls and two hours. Appendix F identifies seeds 0–4. Appendix E says memory/recipe/audit instructions were removed from prompts and guides, while the original baseline tool descriptions were retained; post-success calls remain in whole-episode costs. [Paper v1](https://arxiv.org/html/2610.01939v1#S4.SS1), [paper v2](https://arxiv.org/html/2610.01939v2#S3.SS4), [Appendix E](https://arxiv.org/html/2610.01939v2#A5).

The original public PyRUA commit is `5f2da2939b0066ff15380d9504a0406c70072585`, dated 2026-09-29, before arXiv v1. Its [setup document](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/5f2da2939b0066ff15380d9504a0406c70072585/docs/setup.md#L86) already specifies:

- Codex CLI **0.155.1** for both interfaces, with the real binary selected explicitly.
- A clean Codex home; memories disabled and approvals set to `never`.
- The comparison's **945000** compaction trigger, described as 90% of its gateway's 1050000-token window, with no episode compacted.
- Gateway model identifier **`openai/openai/gpt-6-astra`**. Its unrecognized identifier used Codex's fallback model metadata.
- For a recognized `gpt-6-astra` identifier, the supplied complete catalog changes that entry to fallback behavior. The [contemporaneous guide](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/5f2da2939b0066ff15380d9504a0406c70072585/docs/guide.md#L228) explains why a one-entry catalog is not equivalent and how to inspect direct `function_call` records.

These are contemporaneous author statements and executable source evidence, rather than merely a current recommendation. They still do not prove the CLI executable hash or effective configuration of every original episode: no complete original LIBERO transcript/configuration archive was located in this search. The pinned later [agent documentation](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/docs/guide/agents.md#L24) carries the same settings.

There is a source discrepancy to disclose: both paper versions' §3.3 describe compaction near 272K tokens, whereas the original repository setup says the comparison raised the trigger and had no compaction. Use **945000 as the author's more specific reproduction setting**, save the effective configuration and compaction events, and retain this discrepancy in any paper-reproduction report. This is not evidence that our gateway serves a 1050000-token window. Current [OpenAI configuration documentation](https://learn.chatgpt.com/docs/config-file/config-reference) explains the configuration fields but cannot establish their effective values in the historical runs.

## Search for the three cleaned guides

The pinned RPent revision is `886b3b274d3dd30bbc15615ea512d65ae90bc8b3` (2026-09-18). It is already named in the [original PyRUA setup](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/5f2da2939b0066ff15380d9504a0406c70072585/docs/setup.md#L3). The fixed PyRUA revision used locally is `20dbb21e823030077ff4ddd4463cb91e36277515`.

The bytes below were read from Git at the RPent pin and independently matched to raw files served by the official repository. SHA256 is over the raw UTF-8 file bytes, without newline normalization.

| Stock guide under `robots/libero/guides/` | Bytes | SHA256 |
| --- | ---: | --- |
| `strict_hybrid_guide.md` | 33794 | `c2984c3e02e04674178346ceff1b7047a8bf8d58ce4f0d244553f3304fe8c3e7` |
| `pro_hybrid_guide.md` | 26570 | `48792bcf309716d638fdebbb03a93eb4a17e8320a19b8307cf58421e07025f5c` |
| `env_calibration.md` | 7601 | `65152ed6e2096ee7403f991003b81536a977d836c1160db9e975009bbc938e1a` |

The strict guide directs the agent to AUTO-MEMORY and seed-0 sibling recipes; the PRO guide describes the seed-0 corpus as input and asks the agent to consult it; calibration contains two pointers into global memory. These are concrete cross-episode instructions, not just incidental occurrences of the word “memory.” [Strict guide](https://github.com/RLinf/RPent/blob/886b3b274d3dd30bbc15615ea512d65ae90bc8b3/robots/libero/guides/strict_hybrid_guide.md#L126), [PRO guide](https://github.com/RLinf/RPent/blob/886b3b274d3dd30bbc15615ea512d65ae90bc8b3/robots/libero/guides/pro_hybrid_guide.md#L430), [calibration](https://github.com/RLinf/RPent/blob/886b3b274d3dd30bbc15615ea512d65ae90bc8b3/robots/libero/guides/env_calibration.md#L30).

Both the original and pinned PyRUA `copy_guides` copy the input bytes and record hashes; they do not sanitize them. Thus a clean Codex home or `--guides` alone does not reproduce Appendix E. [Original copier](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/5f2da2939b0066ff15380d9504a0406c70072585/src/pyrualean/play.py#L61), [pinned copier](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/src/pyrualean/play.py#L93).

Search scope on 2026-11-07:

| Public material checked | Result and limit |
| --- | --- |
| Official RPent current-path histories: strict 9 revisions, PRO 11, calibration 4 | All 24 readable snapshots examined. No cleaned three-file set; the pin's three blobs are those from `0e4b8d0cc9834fef8db3b0465aab064f6d9a1ed9` (memory reorganization, 2026-09-04). [History](https://github.com/RLinf/RPent/commits/main/robots/libero/guides/) |
| Earlier `physical_agent/envs/libero/guides/` paths | Ten readable pre-rename snapshots, including first introduction `6c650a6b10b6937ea7542cac3ddc4795ac8d9a07`, `a41631b…`, `43256469…`, and PRO's `ed333956…`. Some early calibration/PRO versions lack a memory path, but the contemporaneous strict guide still contains memory/recipe instructions; they are also materially older operating guides. No clean trio. [Introduction](https://github.com/RLinf/RPent/commit/6c650a6b10b6937ea7542cac3ddc4795ac8d9a07) |
| RPent `main` at `c41c0e6c3dc44e3347070ac1361bc2c288901873` and `reproduce/libero` at `cfd6a3ad8be4d155b6b5a6a0fc671ab0d3350ab7` | Both still contain memory references in all three guides. The reproduction branch is not a recovered PyRUA clean-guide release. [Branch](https://github.com/RLinf/RPent/tree/cfd6a3ad8be4d155b6b5a6a0fc671ab0d3350ab7) |
| PyRUA initial release, pin, current `main` (`e754cf43c822b91f4728777a78071fa4e012c371`), public `page`, `REAL`, `DataFarm` trees | No separate sanitized LIBERO guide trio or full original LIBERO prompt/config/transcript archive found. Main's operating-knowledge file is a different artifact, not the missing trio. [Knowledge file](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/src/pyrualean/knowledge/libero.md) |
| PyRUA public releases and issue list; narrow official-repository commit searches | No release assets or clean-guide pointer found. This is a bounded search, not a proof about unpublished files, every fork, deleted refs or author machines. |

The local checkouts report non-shallow history, but several old Git blobs are absent; whole-object traversal and rename-following returned missing-object errors. To avoid mistaking those failures for absence, the path histories and historical file bytes above were read through GitHub's official API/raw endpoints. No fetch, checkout, repair of those Git databases, or source modification was performed.

## What launch settings are established

| Setting | Strongest evidence | Reproduction interpretation |
| --- | --- | --- |
| Astra `high`, Codex runtime, Pi0.5 and SAM3 | Paper main comparison | Set explicitly; `--reasoning` defaults to `xhigh` in the pinned CLI. |
| CLI 0.155.1 and direct function calls | Original setup/guide, supplied catalog | Pin this binary. The installed Python SDK's CLI 0.167.0 is a separate runtime variant, even if a fake transport test passes. |
| Compaction trigger 945000 | Original setup's explicit comparison setting | Freeze it and record observed compaction. Do not infer endpoint capacity from it. |
| 40 model calls; 7200 seconds | Paper; pinned running guide explicitly says the comparison used 7200 | Keep the two limits distinct. Record requests, valid model replies, tool calls, Python cells, primitives, and post-success replies. |
| `--max-turns 40` | Published launch example and current implementation | This caps Python/program interface executions, not all model replies or shell/guide-reading actions. `finish` is not a counted cell. It is not independently a verified 40-reply limiter. |
| `--images on-demand --feedback pure` | Paper selective-output semantics plus pinned `arms.py` implementation | The appropriate source-level mapping for the code condition, not a recovered original argv. Do not apply on-demand images to the paper's main RPent baseline: that is a separate ablation. |
| Guides on, sanitized, same information for both interfaces | Paper plus copier | Original clean bytes unresolved; stock `--guides` is insufficient. Disabling guides changes to an ablation. |
| Simulator step horizon 10000 | Pinned CLI default | Explicitly record if used; no independent original per-episode horizon record recovered. |
| Request/stream retry count 10 | Pinned `generate._retries()` default | A code default, not proof of the original launch environment. Freeze and report it separately from model-call counts. |
| OpenAI-loop max tokens / nudges / tool choice | OpenAI-runtime options | Do not transfer the SurRoL high/8192/required/0-nudge condition into a claim about historical Codex. No historical Codex output-token cap was recovered. |
| OMP/OpenBLAS/MKL threads 4 | Original setup explicitly labels comparison value | Preserve when preparing the separate LIBERO process; no global shell change needed. |

Implementation references: [pinned CLI defaults](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/src/pyrualean/play.py#L900), [feedback and cell accounting](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/src/pyrualean/arms.py#L329), [retry/provider/catalog configuration](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/src/pyrualean/generate.py#L86), [running guide](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/docs/guide/running.md#L33).

The original `docs/guide.md` describes its decision limit as equivalent to model responses and includes `finish` in that description. The current guide explicitly says code cells and excludes `finish`; the executable pinned counter increments in `_python`. Historical prose equivalence must not replace counting the real conversation. A future hard model-reply cap would be an explicitly documented wrapper/protocol choice unless the exact original enforcement is recovered.

## Proposed Appendix-E-derived cleanup, not yet applied

Prefer obtaining the author's three clean files, generated prompts for both interfaces, and configuration/launch records with hashes. No author message or issue was sent in this task. In their absence, the following is a reviewable **derived cleanup specification**, not an assertion of original byte equivalence. Apply only to copies in a new versioned directory; keep the original pin untouched.

Use the three stock SHA256 values above as preconditions. For each edit, record original filename/line span, deleted text hash, replacement text (if any), rationale and output hash. Line numbers below refer only to that pin. Preserve the remaining text byte-for-byte; avoid global keyword deletion, paraphrasing all guides, or adding knowledge from our SurRoL experiments.

| File / original span | Proposed edit | Preserve |
| --- | --- | --- |
| Strict 126–142, AUTO-MEMORY section | Remove the whole section, including unqualified `feedback_*.md` instructions. | The independently stated grasp/perception rules in later sections. |
| Strict 25, 183–184, 207–208, 585 | Remove the audit-format row/bullet and audit-writing clauses; if needed use a minimal explicit stop/finish clause in the edit manifest. | No teleport, one episode, no reset, honest environment verdict. |
| Strict 521–554, compliance audit and audit-JSON sections | Remove the audit-writing/checklist workflow. Preserve any nonduplicated no-teleport restriction in the shared contract; do not add a success shortcut. | Tool schemas and backend judgement remain untouched. |
| Strict 558–562 | Remove the reference to the external failure-forensics memory, not the ordinary current-episode visual-inspection heuristic. | Retry/inspection advice already present in the guide. |
| Strict 587–603, Reference cases | Remove the whole corpus/seed-0/sibling-recipe section, including its claimed winning pattern. | Live localization rules remain elsewhere. |
| PRO 18–19, 40, 54, 193–195, 251–252, 420–421 | Remove audit-format/writing clauses and external-memory citations. | Frame checks, fixture localization, single-episode recovery, and no reset. |
| PRO 342–351 and 376–404 | Remove output recipe/audit paths, seed-0 corpus instructions and audit schema/workflow. | Runner ownership and native `finish`/success semantics. |
| PRO 430–455 and 457–474 | Remove Existing corpus and cross-episode experiment/recipe expansion agenda. | Existing within-episode operational sections. |
| PRO 484 and 498–500 | Remove memory-read and audit/recipe persistence steps. | Current-episode state/camera localization steps. Renumber only if separately recorded. |
| Calibration 30–34 and 138–144 | Remove only the external-memory pointer clauses and resulting dangling punctuation. | Scene frames, safe geometry, public-proprioception checks and existing operating guidance. |

Some occurrences of “recipe” denote a generic within-episode manipulation procedure (for example Strict 426–452), and some occurrences prohibit using sibling coordinates. They are not instructions to retrieve prior episodes. Keep such operational procedures and prohibitions unless a separate, disclosed guide ablation is intended. Likewise, deleting all calibration constants, task-family examples, ordinary failure-recovery guidance or public state observations would change the supplied operating knowledge beyond Appendix E. The guides may themselves embody prior engineering experience; “no cross-episode memory” must not be misrepresented as “no authored operating knowledge.”

The old guides also contain human setup commands, a different planner/model example, default budget language, and tool-calling-specific image instructions. These are **separate compatibility issues**, not evidence of recovered sanitization. Any precedence note or removal of human-only setup sections must be a second named prompt transformation, symmetric where appropriate and audited in both final prompts. Do not silently change generic manipulator hints while cleaning memory instructions.

Cleaning the three files is not sufficient for the RPent arm. Pinned [LIBERO prompt composition](https://github.com/RLinf/RPent/blob/886b3b274d3dd30bbc15615ea512d65ae90bc8b3/robots/libero/prompt_bundle.py) selects memory-oriented prompt fragments; [system prompt sections](https://github.com/RLinf/RPent/blob/886b3b274d3dd30bbc15615ea512d65ae90bc8b3/robots/libero/prompts/system.py#L382) direct memory reads, sibling recipes and audit output. A derived experiment needs a separately hashed rendered system/user prompt with those instructions removed. Preserve the original primitive/tool descriptions as Appendix E states, even where those descriptions still request episode-local post-success files. Record those calls and prevent cross-episode reads, rather than silently stripping tool descriptions to improve cost.

Before inference, audit the complete visible surface: rendered system/user/API/knowledge text, copied guides, tool descriptions, Codex catalog/base instructions, home/project instructions and accessible files. Scan for memory paths, AUTO-MEMORY, `feedback_*.md`, corpus and sibling recipes, seed-0 references, audit-writing directives and obsolete launch instructions; classify each hit semantically. Check that references point only to the copied guides/current episode; no memory corpus, prior run, evaluation answer, private benchmark geometry or unrelated home is accessible. A keyword scan and clean home are necessary checks, not proof of isolation. In a later authorized fake run, inspect actual file-read/tool events and prompt bytes without loading a simulator; in real episodes retain that evidence and all post-success cost.

## Isolated Codex 0.155.1 installation completed

The new installation uses OpenAI's [official `rust-v0.155.1` release](https://github.com/openai/codex/releases/tag/rust-v0.155.1), published 2026-09-18. It uses the full native Linux x86_64 musl package, including its helpers; no wheel was installed, no existing Python distribution was upgraded, and no global PATH or shell profile was changed.

| Artifact | Verified value |
| --- | --- |
| Installation directory | `/home/robotics/projects/pyrua-libero-paper-tools/codex-0.155.1` |
| Exact release asset | `codex-package-x86_64-unknown-linux-musl.tar.gz` |
| Download bytes | 138838055 |
| Archive SHA256 | `a65b895c6ac1a73629bbe4b864640c86133e94a43b4d67b3103044e1a306d5a2` |
| Native executable | `/home/robotics/projects/pyrua-libero-paper-tools/codex-0.155.1/package/bin/codex` |
| Executable bytes / SHA256 | 269273536 / `0753dfe1d8b87a52436deb13eb1c549661ef4c84fee2c5aa688385eebeccb761` |
| `--version` | `codex-cli 0.155.1`, exit 0 |
| `--help`, `exec --help` | Both exit 0; exec help includes `--strict-config`, `--ignore-user-config`, `--ephemeral`. |
| PyRUA module help with explicit `--codex-bin` | Exit 0; `--codex-bin` and `--codex-home` supported. |

Installation was performed using `wsl -d Ubuntu-22.04 -- python3 -`: standard-library `urllib.request` streamed the [exact release asset](https://github.com/openai/codex/releases/download/rust-v0.155.1/codex-package-x86_64-unknown-linux-musl.tar.gz) into a new exclusive file; length and SHA256 were checked against the release API's digest before extraction. `tarfile` extracted to `package/` only after checking member and link destinations remain inside that new directory. Every extracted file was hashed. This is a downloaded-release checksum match, not a reproducible-build or Sigstore verification.

Local evidence beside the package: `install-record.json` (source, archive digest, file inventory), `verification.json` (exact check argv and output hashes), and `version.*.txt`, `help.*.txt`, `exec-help.*.txt`, `pyrua-help.*.txt`. Help checks used empty homes under the new directory, an explicit minimal environment without API credentials, `PYTHONDONTWRITEBYTECODE=1`, and the existing LIBERO Python solely to render PyRUA help. They establish CLI availability and flag spelling, not provider/config/MCP/sandbox compatibility. No model, service or simulator was started.

A separate team member subsequently ran this exact binary against a **local synthetic SSE/MCP endpoint**: two synthetic Responses requests, one local echo-tool call, and one completed Codex turn passed with `high`, strict configuration and the complete upstream catalog (SHA256 `6cc8df067068c77a87752fb2d5bbbb592f773bf0333736ffa3b6e64728a0454b`). This sent zero real-provider requests and started no robot/simulator. The report is `/tmp/pyrua-codex-preflight-paper0155-fake-20261107-final/report.json`, SHA256 `71e6059e9dddc35c06201305a70ef545c1dcd5e4ff1acacfb7fa43909e765a66`; the non-sensitive summary is `_internal/setup/libero-paper-20261107/codex-preflight-fake-validation.json`. Synthetic token usage is fixture data, not model expenditure. This check does not establish EasyCLIProxyAPI/Astra compatibility. The probe also found that 0.155.1 lacks `--no-daemon`; do not transfer that newer CLI option into the pinned launch.

The already verified 303-distribution LIBERO environment still has its SDK/CLI 0.167.0. Select the standalone native binary explicitly instead of changing that environment:

```bash
# Help-only check: already performed, no inference.
LIBERO_CODEX_BIN=/home/robotics/projects/pyrua-libero-paper-tools/codex-0.155.1/package/bin/codex
"$LIBERO_CODEX_BIN" --version
"$LIBERO_CODEX_BIN" exec --help
/home/robotics/projects/pyrua-libero-paper-env/bin/python -B -m pyrualean.play \
  --codex-bin "$LIBERO_CODEX_BIN" --help
```

For a future authorized PyRUA launch, pass this path through `--codex-bin` and a new per-run `--codex-home`; the [pinned `_codex_argv`](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/src/pyrualean/play.py#L173) puts the supplied executable directly in argv[0]. `PYRUALEAN_CODEX_BIN` is also supported. RPent's original setup names `CODEX_BIN` for its tool arm. An invocation-local PATH can be an additional fallback, but it is less explicit and is not needed for PyRUA. The newer Python SDK driving an older standalone binary remains a compatibility question for the RPent tool arm, to be tested against a fake endpoint before inference; installing this binary alone does not resolve it.

## Next executable work

1. Preserve the completed **0.155.1 fake** Responses/MCP evidence and use that binary for the separately authorized real transport preflight. Bind the supplied full catalog, reasoning `high`, trigger 945000 and clean configuration explicitly. Verify emitted requests, direct function-call shape and recorded usage; do not extrapolate real-provider behavior from the synthetic probe, a 0.167.0 probe or a Chat Completions test.
2. Freeze a prompt provenance record. If exact author files remain unavailable, implement the proposed copy-only cleanup as a named derived condition, preserve edit manifests/hashes, and review both rendered interface prompts. Do not advertise byte-exact original prompt reproduction.
3. Resolve and predeclare model-call accounting separately from the native cell counter. A paper-oriented report must identify the precise stopping rule and account for guide/shell and post-success model replies, retries and compactions.
4. Only after the separate memory/resource readiness checks and authorized transport/model-loading tests, run the fixed development case. Save executable/catalog/config/prompt/guide hashes and all observed costs. A later full LIBERO-PRO comparison still requires its complete paired 40-task × 5-seed matrix; one development case is not that benchmark.

The current operational blockers are exact clean-prompt provenance, verified call enforcement and transport/stack readiness. The author's CLI version is now locally available without disturbing the accepted environment.
