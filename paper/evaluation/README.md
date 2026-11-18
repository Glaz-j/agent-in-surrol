# What Do Robot Agents Control? Evidence from Ten SurRoL Tasks

**Zhaoye Wu, School of Informatics, Xiamen University.** GitHub preprint, 18 November 2026. [Read the PDF](main.pdf) · [LaTeX source](main.tex) · [Data and figures](../../results/agent-evaluation-analysis-2700-v1-20261118/README.md).

This project preprint uses the ICLR 2027 style. Current and future repository revisions use the space needed for the evidence, with no fixed main-text page limit. The experiment used the registered `gpt-6-astra` route for every method and effort setting.

### What the paper finds

On the same 100 normal scenes at high requested effort, direct tools and PyRUA completed 100, ReAct 99, CodeAct 89 and Code as Policies 88. Figure 1 reconstructs a bimanual transfer from its archived action sequence. Figure 2 shows high-effort unconfirmed completions by task and the concentration of unconfirmed completions on bimanual tasks across all three efforts. Appendix N contains the full task-by-effort matrix. On ActiveTrack the guide recommends a full-horizon tracker call. The agent issued it and the tracker handled all 500 steps. On BiPegTransfer the guide specifies when to refresh the grasp point and the order of gripper actions. PyRUA used the live point to construct approach and descent targets for the local servo. Figure 3 aligns both runs by transfer phase. Figure 4 plots wall time against model requests saved for all 100 high-effort pairs.

PyRUA used 283 fewer requests across the suite. It finished 13.5 seconds earlier on average in the 73 scenes with fewer requests and 0.6 seconds later in the 27 ties, measured over the full process. These are descriptive comparisons. The [BiPegTransfer records](../../results/agent-evaluation-task-requests-v1-20261118/README.md) include all ten paired scenes and the individual responses used to draw the handoff. Appendix M reports absolute and relative request savings by task.

### What the scores mean

All five interfaces receive the same affordances, including derived geometric targets and local controllers. The 2,700 attempts include normal scenes at three requested reasoning settings, high-effort wording and gain changes, and additional high-effort generations. The [task scoring contracts](../../results/agent-evaluation-score-contract-v1-20261118/README.md) specify what each endpoint measures. ActiveTrack uses the adapter's fixed-horizon survival criterion. Costs are reported as observed resource buckets with two requests of unknown usage.

### Rebuild the paper

From the repository root, use Python with NumPy and a TeX distribution providing `pdflatex`, `bibtex` and `pgfplots`. The following command uses only released data. Versions used for this release appear in the [environment record](../../results/agent-evaluation-analysis-2700-v1-20261118/environment.json).

~~~bash
python paper/evaluation/build.py \
  --analysis results/agent-evaluation-analysis-2700-v1-20261118/analysis.json \
  --figures results/agent-evaluation-analysis-2700-v1-20261118/figures \
  --phases results/agent-evaluation-analysis-2700-v1-20261118/phases/phases.json \
  --outcomes results/agent-evaluation-outcomes-2700-v1-20261118/outcomes.json \
  --codeact-audit results/agent-evaluation-codeact-block-audit-2700-v1-20261118/audit.json
~~~

The full build joins the task-request supplement to verified normal-panel batch audits. It writes the 100 Figure 4 pairs to `build/cost-pairs.csv`. Time differences use full-process wall seconds and all differences use direct tools minus PyRUA. The builder checks hashes and full-matrix joins, regenerates numerical tables and validates references and layout warnings. The [manuscript manifest](manuscript-evidence.json) identifies the released PDF, authored sources and data inputs. The [visual review](manuscript-visual-review.json) binds the reviewed page renders. A new TeX build can embed a different timestamp.

The PDF build uses the released handoff figure directly. To regenerate its three frames and height plot in the project's SurRoL environment, run `python paper/evaluation/render_handoff.py`. The script replays the archived commands, checks both tip coordinates at every step and verifies the endpoint. Figure 7 uses the per-scene repeat triplets in the audited analysis.

The post-hoc frozen CaP control adds 100 deployments on the same scenes. One unchanged seed-0 development program per task completes 90/100 with zero deployment model calls. Fresh CaP-high policies complete 88/100. Only two BiPegTransfer pairs differ. See the [policies and scene-paired receipts](../../results/agent-evaluation-frozen-cap-v1-20261118/README.md).

### Evidence

- [Full analysis and offline reconstruction](../../results/agent-evaluation-analysis-2700-v1-20261118/README.md), [156 reviewed noncompletions and unknowns](../../results/agent-evaluation-outcomes-2700-v1-20261118/README.md), and [CodeAct response-to-execution audit](../../results/agent-evaluation-codeact-block-audit-2700-v1-20261118/README.md).
- [Frozen protocol and 91 batches](../../results/agent-evaluation-formal-v1-20261117/README.md), [reconstruction source capsule](../../results/agent-evaluation-source-capsule-v1-20261118/README.md), and [clock definitions](../../docs/surrol-agent-evaluation-timing-origin-review-20261118.md).
- [Citation review for the preceding 13 references](../../results/agent-evaluation-reference-review-v2-20261118/README.md). The final appendix adds published policy scores from [Huang et al., Table I](https://arxiv.org/pdf/2302.09772#page=5). The [2,000-attempt interim PDF](working-draft.pdf) and the [historical recovery study](../README.md) remain available separately.
