# Development-screen manuscript components

These components prepare the completed efficiency/recovery screens for the next
manuscript revision. They contain **development results only**. They do not read
the active independent run and are not yet included in `paper/main.pdf`.

- `framing.tex`: replacement introduction centered on the resources spent on
  motion, local recovery and inference. It states the study design without
  inserting independent outcome claims before the complete analysis.
- `setting.tex`: consolidated system description and earlier interface/reuse
  results, with development exposure and resource scopes explicit.
- `methods.tex`: exact execution, monitoring, continuation and inference rules.
- `related_work.tex`: consolidated replacement for the earlier related-work
  section, covering all 24 bibliography entries without appending duplicate
  paragraphs. Primary source metadata was checked on
  2026-11-12, including RoboDoctor (arXiv:2610.35604).
- `development.tex`: complete screen findings, including strong simple controls,
  rejected helper requests, negative mechanisms and research costs.
- `appendix.tex`: seven detailed tables retaining all synthesis, block,
  guarded-runtime, code/parameter, scheduling, allocation and diagnostic
  configurations. Allocation rows report ranges over scheduler replays, not
  independent physical success denominators; prefix reconstruction is charged
  inside the diagnostic totals.
- `*_rows.tex`, `numbers.tex`: generated tables and numerical macros.
- `deployment`, `scheduling`, `helpers` (PNG and SVG): generated scientific figures.
- `evidence.json`: report hashes and generation checks.

From the repository root:

```bash
python paper/prepare_campaign.py
```

This reconstructs the 240-case cross-source comparison, 90-case helper comparison
and 84-case budget curve from their audited artifacts before rendering. It also
requires all synthesis/feedback replicates, all nine block configurations, all
four code/parameter combinations and all 219 allocation replays. Float aggregates
allow `1e-12` cross-Python summation differences; counts, success labels and hashes
remain exact. All fourteen source reports are recorded by SHA-256. It runs no
model or simulator. `--tables-only` omits Matplotlib.

The main paper will incorporate these components together with the completed,
audited independent result. The current published PDF continues to represent the
previous completed phase. Use the full results and their denominators rather than
the plots alone when interpreting the screens.
