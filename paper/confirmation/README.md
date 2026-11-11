# Independent-confirmation manuscript components

These components are integrated into `paper/main.pdf` from the complete, audited
1,584-attempt matrix. All original slots are retained, including two classified
provider faults. The final paired report and generated evidence bind the complete
raw results and frozen analysis.

- `design.tex` describes the frozen coverage, disturbances, controls, statistical
  estimands, service-fault disposition and accounting.
- `results.tex` places the complete success and scheduling tables and paired
  effect figure. Its generated `amortization_notes.tex` carries the analysis's
  research-cost/deployment-saving ratio into the paper, including missing usage
  in numerator and denominator. This ratio uses attempted episodes and the
  measured source-zero normal scene mix, not successful episodes or dollars.
  Interpretive conclusions use the final audit, including regressions and the
  absence of a success advantage over simple flags.
- `appendix.tex` presents all 24 predeclared contrasts, 24 conditional PSM motion
  comparisons, all 39 source/setting/task rows, native service bounds and unique
  resource totals. Supplemental all-attempt process-wall and model-wait medians
  and 90th percentiles describe observed durations without a controlled-speedup
  interpretation; failed and interrupted attempts remain included.
- `case_studies.tex` and `cases/` contain three explicitly post-hoc illustrative
  scenes with all five offline arms retained. The figure is bound to the
  final complete audit and remains an illustrative, post-hoc selection. Its generator
  verifies initial-state matching, result/trace hashes, and complete physical
  step coverage. All fifteen selected arm traces are retained.

The following commands produced the release, from the repository root. Audit
and comparison outputs already exist: for a recheck, choose fresh output paths
and propagate them through the downstream commands. Do not overwrite originals:

```bash
python scripts/report_confirmation_suite.py runs/confirmation-main-v1-20261112 --disposition results/efficiency-recovery-20261112/confirmation-infrastructure-disposition-v1.json --out results/efficiency-recovery-20261112/confirmation-main-final-audit.json
python scripts/compare_confirmation.py runs/confirmation-main-v1-20261112 --audit results/efficiency-recovery-20261112/confirmation-main-final-audit.json --out results/efficiency-recovery-20261112/confirmation-main-paired-final.json
python scripts/render_confirmation_report.py results/efficiency-recovery-20261112/confirmation-main-paired-final.json --out results/efficiency-recovery-20261112/confirmation-main-report.md
python paper/prepare_confirmation.py results/efficiency-recovery-20261112/confirmation-main-paired-final.json
python paper/prepare_case_studies.py results/efficiency-recovery-20261112/confirmation-main-final-audit.json
```

The analysis rejects partial coverage and unclassified faults. The presentation
generator reconstructs the comparison before writing numeric macros, tables,
PNG/SVG figures and their evidence hashes. Provider-censored original attempts
remain present: complete artifact coverage does not imply a clean service run.
Known tokens inside interrupted episodes are included; unknown usage is neither
zero nor a basis for a claimed exact amortization threshold.

After regenerating assets, run `python paper/build.py`, inspect the rendered
pages, and run `python paper/prepare_release.py` to update the integrated hashes. A separately labeled synthetic fixture has exercised the tables and
figures and exposed a float-only appendix heading, which was corrected. Fixture
numbers, images and PDF are internal QA material and are not paper results.

Use `\input{research_appendices.tex}` after `\appendix` for the combined research
appendices. This wrapper flushes each experiment family's pending tables before
the next section, then starts a separate execution-evidence section. Directly
concatenating all three components lets LaTeX move development tables below the
independent-comparison heading and split case-study prose around unrelated floats.
The wrapper ends with `paper/reproducibility.tex`, which maps original reports,
the independent freeze and the resource-accounting boundary.

Auditors create their output with exclusive mode. When repeating an existing
audit, use a fresh `--out` path inside the repository (for example a new ignored
`_internal/recheck/` directory) and pass that audit to the comparison command.
Do not delete or overwrite the published original report to make the command
run. Presentation generation alone reads reports and makes no model requests or
simulator episodes; rerunning physical trials is a separate operation.
