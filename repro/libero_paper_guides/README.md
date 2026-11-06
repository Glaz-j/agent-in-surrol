# Disclosed Appendix-E-derived LIBERO guides

These are **derived copies, not recovered original paper prompt bytes**.
Condition: `libero-appendix-e-derived-v1`. Source: [RPent at
886b3b274d3dd30bbc15615ea512d65ae90bc8b3](https://github.com/RLinf/RPent/tree/886b3b274d3dd30bbc15615ea512d65ae90bc8b3/robots/libero/guides).
The upstream operating text is licensed under Apache-2.0; see `LICENSE`.

`derived/` contains exactly the three policy-readable Markdown guides.
`build.py` applies 25 fixed source-span deletions and adds a provenance comment.
It adds no robot instruction or successful strategy. `manifest.json` records
source/output raw SHA256 values, original lines and byte offsets, exact removed
and retained text, rationales, and the ambiguous material deliberately retained.
The transformation is deliberately narrower than the initial proposal in the
provenance document: generic operating knowledge and ambiguous experiment/setup
instructions are retained rather than silently removed.

The copied guides and native static code prompt contain no remaining explicit
memory retrieval directives or external `feedback_*` identifiers under the
recorded scan. This is **not** certification of the entire paper setup: retained
legacy instructions require review, and RPent's unmodified system/user prompts
still request memory access. Original shared tool descriptions also still refer
to recipe/audit files, as Appendix E explicitly retained those descriptions.
See [the audit](../../docs/libero-derived-guides-20261107.md) and
`validation/report.json` for the findings and limits.

## Rebuild and verify without inference

The rebuild needs only the Python standard library and the pinned raw sources.
It refuses mismatched source hashes and refuses to overwrite an existing output.
No environment, runtime or model is imported by `build.py`.

```bash
cd /mnt/e/so101/project_trials/pyrua-surrol
SOURCE=/home/robotics/projects/pyrua-libero-paper-src/RPent/robots/libero/guides
python3 -B repro/libero_paper_guides/build.py --source-dir "$SOURCE" --check

# Optional independent reconstruction: /tmp/libero-derived-rebuild must be new.
python3 -B repro/libero_paper_guides/build.py --source-dir "$SOURCE" \
  --output-root /tmp/libero-derived-rebuild --write
```

`verify_native.py` uses the already installed LIBERO Python to import native
prompt definitions, intercepts `play_episode` before any episode is launched,
checks flag propagation, calls the real guide copier, and renders/scans static
prompts and source tool descriptions. It never calls an agent, robot or service.
Its surrogate task card has no initial state/images; the recorded native code
prompt is consequently a static inspection artifact, not a real episode prompt.

```bash
/home/robotics/projects/pyrua-libero-paper-env/bin/python -B \
  repro/libero_paper_guides/verify_native.py \
  --pyrua-root /home/robotics/projects/pyrua-libero-paper-src/PyRUA-Lean \
  --rpent-root /home/robotics/projects/pyrua-libero-paper-src/RPent \
  --out /tmp/libero-derived-native-audit
```

The output directory must be new. The checked-in `validation/` contains the
completed audit; ignored `validation-first-pass/` and `validation-before-*/`
directories preserve intermediate checks locally and are not the final inputs.

## Native guide selection

For a later separately configured native launch, the verified argument fragment
is:

```text
--guides --guides-dir /mnt/e/so101/project_trials/pyrua-surrol/repro/libero_paper_guides/derived
```

Pass **`derived/` only**. Native custom-directory behavior copies every `*.md`
there; pointing it at this package root would expose this host README instead
of the intended three guides. Do not expose `manifest.json`, validation evidence,
deleted source fragments, old results or source memory to the policy. The probe
establishes parser/copy/prompt-note behavior, not filesystem isolation or whether
a future agent actually reads the guides. No benchmark is launched by these
commands.
