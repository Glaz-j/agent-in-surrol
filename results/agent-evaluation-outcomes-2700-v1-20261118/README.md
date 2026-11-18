# Outcome index for all 2,700 attempts

| Observed terminal category | Attempts |
|---|---:|
| Confirmed benchmark completion | 2,544 |
| Normal agent return with the endpoint unfinished | 107 |
| Environment horizon with the endpoint unfinished | 46 |
| Provider interruption | 2 |
| Host startup failure | 1 |

The [case index](outcomes.json) joins the 91 sealed batch records to each required source-linked review. All 156 unconfirmed cases have a completed review, with an empty pending queue. The startup failure occurred before environment construction and has an unknown native verdict. The two interrupted requests have unknown usage. Cases keep their original attempt IDs and denominators.

Use the [episode event table](episode_events.csv) to locate a task, seed, method and stop condition. Descriptive cause labels can overlap. The [full analysis](../agent-evaluation-analysis-2700-v1-20261118/README.md) gives the paired comparisons and offline regeneration commands.
