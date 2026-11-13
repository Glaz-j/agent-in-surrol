# Native API documentation for online repair

The frozen online repair prompt lists the PSM API signatures and return fields,
but omits the documented bound `0 < step_clip <= 0.01 * world_scale`.
The native adapter enforces that bound. The isolated
[`ContractFactorialTransport`](../repro/monitor_api_contract/transport.py)
offers an `abbreviated` control and a `native` treatment that renders the API
reference from `SurrolRobot` using PyRUA's own `api_reference` function.

The treatment replaces the abbreviated API section while retaining the local
repair instructions. It records the exact system text and its UTF-8 SHA-256 in
`allocation/api-contract.json`; the ordinary proposer separately archives and
charges the actual complete model request. This changes all API documentation,
not only the motion bound, so a future comparison cannot isolate the effect of
that single sentence.

The existing source dispatch, native termination handling, feature-support
fallback, action selection, local-body validator, model budget and calibration
rules remain in place. Arguments are not clamped or rewritten. Invalid proposals
and unsuccessful executions still consume their original budget slots. No frozen
experiment imports this new namespace or changes its recorded evaluation plan.

Four tests cover the native documentation, archived request identity, equivalent
dispatch and charging under valid and invalid synthetic responses, legal terminal
feedback, and unsupported-feature fallback. Run them in the configured native
environment:

```sh
python -m unittest tests.test_monitor_api_contract -v
```

The tests use synthetic provider responses and make no network requests or robot
rollouts. This is an implementation correction with protocol-level tests, not a
performance result or a proposed research contribution. A separate study must
freeze its code, prompts, budgets and fresh scenes before using the treatment;
historical failures cannot be silently retried or relabeled as corrected results.

A separate [native parity preflight](../results/monitor-api-contract-preflight-v1-20261113/summary.md)
has now passed for 18 physical executions with zero model requests. The old,
abbreviated and native-documentation transports produced identical actions,
final states, public queries and intervention events on all six paired scenes.
This checks the native execution path, including one four-step recovery per
transport; it does not measure how documentation changes model-generated repairs.
