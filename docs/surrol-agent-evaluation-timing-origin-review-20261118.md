# Timing origin clarification

This source review clarifies the implemented clock origins without changing
runtime code, observations, episodes, exported metrics or statistics. The
frozen analysis plan informally says time starts at the first model request.
The actual shared origin is creation of the episode-wide request meter,
immediately before method dispatch. It also includes the method's generation
setup before the first provider call. It cannot be relabeled as a measured
first-network-request timestamp or internal model reasoning time.

The frozen implementation establishes the following intervals:

- `repro/agent_evaluation/transport.py`: the meter records `started` using its
  performance clock during construction.
- `repro/agent_evaluation/episode.py`: `measurement.agent_start` is assigned
  `meter.started` before `run_method`; `agent_end` is recorded when the method
  returns, including an unsuccessful return.
- `repro/budget_pilot/episode.py`, `CompletionClock`: the first observed
  successful environment step is timestamped after the backend step. Both
  environment-verdict and protocol-return durations subtract the shared agent
  origin. ActiveTrack uses its frozen adapter survival verdict.
- `repro/paired/process_watchdog.py`: process wall time starts before opening
  the fresh process log and launching the worker, and ends after worker exit.
  It includes startup, execution and artifact writing. The analyzer uses this
  outer process receipt, rather than assuming it shares the agent-clock origin.

All four complete source-file hashes were checked against the frozen protocol
and match. The manuscript protocol and completion-curve caption now state the
exact origin. No timestamps are shifted or reconstructed, and no model or
environment execution is added. The existing working PDF remains its historical
bound snapshot; final typesetting will include this clarification.
