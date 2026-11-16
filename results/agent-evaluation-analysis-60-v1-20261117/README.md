# Interim analysis of 60 audited formal episodes

This snapshot covers the first two immutable batches of the registered 2,700-episode evaluation. All 60 attempts have confirmed native success, with 133 client requests and 1,439,308 reported total tokens. These are four scene IDs in three camera tasks, not the complete ten-task suite. No method ranking, noninferiority claim, or confirmatory hypothesis test is released from this incomplete snapshot.

The matrix still contains five methods, three reasoning levels, and the four registered panels. The analysis does not remove failures, change prompts, alter the running experiment, or reclassify development episodes as formal tests.

## Rebuild

Run from the repository root with Python and NumPy. Use fresh output directories; published snapshots are immutable.

```bash
python scripts/analyze_agent_evaluation.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases results/agent-evaluation-formal-v1-20261117 \
  --out NEW_ANALYSIS_DIRECTORY --interim
python scripts/plot_agent_evaluation.py \
  --analysis NEW_ANALYSIS_DIRECTORY/analysis.json \
  --out NEW_FIGURE_DIRECTORY
```

The analyzer rebuilds the aggregate from published batch evidence and verifies its registered coverage and hashes. Regeneration after additional batches produces a later snapshot, not these exact 60 rows. Without `--interim`, an incomplete matrix is rejected. The plotter additionally requires Matplotlib; the checked figure environment is Python 3.11.17, NumPy 1.26.4, Matplotlib 3.11.2. No dependency changes were made to the running experiment environment.

## Outputs and interpretation

- `analysis.json`: coverage, all-attempt resource accounting, time summaries, task results, repeat patterns, provenance and analysis source hash. Confirmatory comparisons are deliberately empty until the full matrix is audited.
- `configuration_summary.csv`: planned and attempted denominators, confirmed completions, unknown verdicts, infrastructure failures, request totals, usage buckets, time medians and P90.
- `task_success.csv`: task-specific attempted denominators and completion counts.
- `completion_curves.csv`: fraction of attempts with confirmed physical success by each five-second threshold. Failed attempts do not acquire a completion time.
- `figures/`: vector PDF/SVG and PNG previews of task coverage, per-attempt token buckets and completion-time curves. Every figure is visibly marked INTERIM. `figures.json` binds each artifact to the analysis and plotting source hashes.

Tokens are not dollar costs. Cached input, uncached input, and output are reported separately; reasoning tokens are included in output, not added a second time. Unknown usage is never replaced with zero. Physical-time medians include only successful episodes and cannot by themselves establish overall speed superiority. The completion curves retain all attempts in their denominators; their time axis is linear to 30 seconds and logarithmic thereafter.

The registered final analysis uses 10,000 paired within-task bootstrap draws with RNG seed 2026111707, exact McNemar tests, and Holm correction within the prespecified 12/5/10 comparison families. It reports complete-case resource comparisons with their exclusions and native-verdict sensitivity when infrastructure outcomes are unknown. All-success bootstrap intervals do not establish equivalence. Six statistical tests include known-effect synthetic counterexamples; those fixtures are not experimental results.

The old `paper/main.pdf` remains the historical recovery study. These artifacts support its eventual replacement by the complete online-agent evaluation paper; they are not a completed new manuscript.
