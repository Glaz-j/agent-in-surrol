# Common-bank acquisition diagnostic

Paid bank: 648 native attempts, 0 model attempts, 25310 physical steps, 6051 state queries.

| Replay | New known score | Invalid new labels | Exposed pairs | Known resource score |
|---|---:|---:|---:|---:|
| adaptive | 16.000 | 0 | 162 | 18927.000 |
| random_27101 | 19.500 | 0 | 162 | 18710.000 |
| random_27102 | 17.500 | 0 | 162 | 18906.000 |
| random_27103 | 15.500 | 0 | 162 | 18538.000 |

one paid native bank; one adaptive and three random acquisition replays; not three independent LLM searches

The score measures discovery of the historical counterexample heuristic under equal query-count ceilings, not held-out program success. Unknown labels remain explicit. Replay-exposed resource scores do not replace the cost of collecting the full bank.

These replays do not satisfy the planned three independent generation-search repetitions.
