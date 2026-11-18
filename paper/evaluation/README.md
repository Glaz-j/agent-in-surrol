# When Robot Agents Tie at 100/100: A Paired Evaluation in SurRoL

**Zhaoye Wu, School of Informatics, Xiamen University.** GitHub preprint, 18 November 2026. [Read the PDF](main.pdf) · [LaTeX source](main.tex) · [Data and figures](../../results/agent-evaluation-analysis-2700-v1-20261118/README.md).

The main text occupies nine pages in the official ICLR 2027 style. The references and appendix bring the PDF to 20 pages. The experiment used the registered `gpt-6-astra` route for every method and effort setting.

### What the paper finds

On 100 paired normal scenes at high effort, direct tools and native online PyRUA both reach 100/100. PyRUA uses 397 requests to direct tools' 680 and reaches physical completion 9.50 seconds earlier on average (95% paired interval 8.28–10.74). On 73 scenes PyRUA uses fewer requests and on 27 the counts tie. Two bimanual tasks contribute 150 of the 283 requests saved. [Figure 1 and the near-median BiPegTransfer trace](../../results/agent-evaluation-task-requests-v1-20261118/README.md) give absolute and relative savings for every task. Page 5 presents the ten BiPegTransfer pairs (51 vs. 123 state reads and 177 vs. 86 model requests, direct vs. PyRUA) before aligning the seed 871001 example by transfer phase. All 680 normal high-effort direct responses contained one tool call, with independent calls permitted to batch. CaP uses 100 requests for 88 completions. The registered low-to-high comparisons find no significant completion gain for any interface after adjustment. On 20 fixed initial states per method, three generations distinguish recurring failures from changes in verdict across sessions.

### What the scores mean

All five interfaces receive the same affordances, including derived geometric targets and local controllers. The 2,700 attempts include normal scenes at three requested reasoning settings, high-effort wording and gain changes, and additional high-effort generations. The [task scoring contracts](../../results/agent-evaluation-score-contract-v1-20261118/README.md) specify what each endpoint measures. ActiveTrack uses the adapter's fixed-horizon survival criterion. Costs are reported as observed resource buckets with two requests of unknown usage.

### Rebuild the paper

From the repository root, use Python with NumPy and a TeX distribution providing `pdflatex` and `bibtex`. The following command uses only released data. Versions used for this release appear in the [environment record](../../results/agent-evaluation-analysis-2700-v1-20261118/environment.json).

~~~bash
python paper/evaluation/build.py \
  --analysis results/agent-evaluation-analysis-2700-v1-20261118/analysis.json \
  --figures results/agent-evaluation-analysis-2700-v1-20261118/figures \
  --phases results/agent-evaluation-analysis-2700-v1-20261118/phases/phases.json \
  --outcomes results/agent-evaluation-outcomes-2700-v1-20261118/outcomes.json \
  --codeact-audit results/agent-evaluation-codeact-block-audit-2700-v1-20261118/audit.json
~~~

The full build also reads the released task-request supplement linked above and verifies it against the analysis. The builder checks hashes and full-matrix joins, regenerates numerical tables and validates references and layout warnings. The [manuscript manifest](manuscript-evidence.json) identifies the released PDF, authored sources and data inputs. The [visual review](manuscript-visual-review.json) binds the reviewed page renders. A new TeX build can embed a different timestamp.

### Evidence

- [Full analysis and offline reconstruction](../../results/agent-evaluation-analysis-2700-v1-20261118/README.md), [156 reviewed noncompletions and unknowns](../../results/agent-evaluation-outcomes-2700-v1-20261118/README.md), and [CodeAct response-to-execution audit](../../results/agent-evaluation-codeact-block-audit-2700-v1-20261118/README.md).
- [Frozen protocol and 91 batches](../../results/agent-evaluation-formal-v1-20261117/README.md), [reconstruction source capsule](../../results/agent-evaluation-source-capsule-v1-20261118/README.md), and [clock definitions](../../docs/surrol-agent-evaluation-timing-origin-review-20261118.md).
- [Citation review for the preceding 13 references](../../results/agent-evaluation-reference-review-v2-20261118/README.md). The final appendix adds published policy scores from [Huang et al., Table I](https://arxiv.org/pdf/2302.09772#page=5). The [2,000-attempt interim PDF](working-draft.pdf) and the [historical recovery study](../README.md) remain available separately.
