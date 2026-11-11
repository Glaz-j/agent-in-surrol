# Literature update for preprint revision 2

Verified on 2026-11-10. The bibliography expands from 7 to 19 cited entries. Added entries use the authors' arXiv records for title, authorship, version, year, and method description. A preprint citation does not imply conference acceptance. ReAct's 2023 year follows the revised camera-ready record; RLBench and ProgPrompt are cited by their original arXiv versions. ASPIRE is pinned to v2.

| Added reference | Primary source | Specific connection discussed |
|---|---|---|
| SayCan | [Ahn et al., 2022](https://arxiv.org/abs/2204.01691) | Grounding language-based skill selection with value functions |
| Inner Monologue | [Huang et al., 2022](https://arxiv.org/abs/2207.05608) | Closed-loop planning with success, scene, and human feedback |
| ProgPrompt | [Singh et al., 2022](https://arxiv.org/abs/2209.11302) | Programmatic action/object specifications and executable examples |
| VoxPoser | [Huang et al., 2023](https://arxiv.org/abs/2307.05973) | Composing visual-geometric value maps for trajectory planning |
| CodeAct | [Wang et al., 2024](https://arxiv.org/abs/2402.01030) | Executable Python actions and interpreter-based interaction |
| ReAct | [Yao et al., 2023](https://arxiv.org/abs/2210.03629) | Interleaving reasoning, actions, and observations |
| Self-Refine | [Madaan et al., 2023](https://arxiv.org/abs/2303.17651) | Iterative generation, self-feedback, and revision |
| ASPIRE | [Lu et al., 2026, v2](https://arxiv.org/abs/2607.00272v2) | Execution traces, diagnosis, validation, skill libraries, evolutionary search |
| COAP / Embodied Turing Machines | [Hu et al., 2026](https://arxiv.org/abs/2610.12369) | Stateful reusable code without an online VLM/VLA |
| AdaRSI | [Wang et al., 2026](https://arxiv.org/abs/2610.20474) | Saved-state substep retries and selective executor fine-tuning |
| LIBERO | [Liu et al., 2023](https://arxiv.org/abs/2306.03310) | Declarative/procedural knowledge transfer and lifelong evaluation |
| RLBench | [James et al., 2019](https://arxiv.org/abs/1909.12271) | Diverse manipulation tasks, observations, and motion-planned demonstrations |

The manuscript describes these mechanisms and relates them to the questions studied here. It does not present their published success rates as matched SurRoL baselines. PyRUA-Lean, PyRUA-RSI, and SurRoL remain explicitly credited as upstream components. The existing RoboRSI, Voyager, Reflexion, and Code as Policies references are retained and incorporated into the expanded discussion.

No new robot experiments or model requests were used for this revision. The data tables, figure data, frozen protocols, and source evidence retain their previous identities.

## Revision 3: adaptive inference and code performance

Verified on 2026-11-12 against the primary pages below. This revision adds four
cited references (23 total); it does not add unfinished experiment results to
the manuscript.

| Added reference | Primary source | Connection |
|---|---|---|
| PyRUA-REAL | [Wang et al., 2026](https://arxiv.org/abs/2611.06768) | Physical exploration accumulates memory and executable skills, including deployment without an online agent |
| React When You Need To | [Wu et al., 2026](https://arxiv.org/abs/2609.22587) | Visual events adapt VLA inference intervals during execution |
| ECO | [Lin et al., OSDI 2026](https://www.usenix.org/conference/osdi26/presentation/lin-hannah) | Profiling localizes opportunities; staged checks validate generated performance changes |
| PerfCoder | [Yang et al., Findings ACL 2026](https://aclanthology.org/2026.findings-acl.675/) | Annotated optimization trajectories and runtime feedback support interpretable strategies |

The discussion distinguishes inference interaction, physical movement and
end-to-end completion time. It does not treat these papers' results as matched
SurRoL controls, nor claim that the software optimizers were fully reproduced.
The ongoing robot campaign is recorded separately in the development protocols.

## Revision 4: complete mechanism and independent study

The integrated manuscript cites all 24 entries. The additional [RoboDoctor primary record](https://arxiv.org/abs/2610.35604), verified on 2026-11-12, informs the discussion of when to intervene, how to allocate control, and how applicability conditions affect reusable experience. It is discussed as related work rather than a matched full-system reproduction. All related-work prose is consolidated in `campaign/related_work.tex`.

This revision integrates the completed ten-mechanism screen and 1,584-attempt independent result. Manuscript preparation itself makes no additional robot executions or model requests. Earlier literature-update sections above retain their historical status statements.
