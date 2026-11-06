# Repair v3 figure artifacts

`repair-development.png` and `.svg` show complete development success counts, paired repairs/regressions against the shared original policy, and all candidate generation tokens by method. The success axis starts at zero. Token bars include every rejected candidate and exclude shared source generation and the separate stopped v2 campaign. Cached/reasoning details are subsets and are not stacked again.

`pegtransfer-all-cases.png` and `.svg` include every seed 0–39 for every method; none of the failures are omitted. BiPegTransfer and NeedleRegrasp retain P0 for all methods and are reported in the full table. Identical policy/case records share a physical artifact; these are not independent repeated trials.

All scenes are known development cases, with one search replicate. No error bar, statistical superiority, held-out generalization, dollar savings, or isolated selector effect is claimed. Method names and limitations are defined in the [complete report](../README.md).

`figure_numbers.json` binds both complete report hashes and the plotting source, includes every final case outcome and paired repair/regression ID, and reports source seed 0 separately. Rebuild from the repository root using Python with Matplotlib installed, to a new output directory:

```text
python -B results/repair-development-v3-20261107/final/make_figures.py --report results/repair-development-v3-20261107/final/report.json --independent results/repair-development-v3-20261107/final/independent-check.json --out NEW_OUTPUT_DIRECTORY
```

The published figures were generated with the existing compatible WSL environment and Matplotlib 3.11.2. Both PNGs were visually checked for legibility and clipping. SVG/PNG byte equality across rendering environments is not asserted.
