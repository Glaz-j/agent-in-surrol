# Observed timing analysis: validation

This analysis-only update implements the registered separation of request
waiting and recorded tool execution. It does not change model requests,
prompts, controllers, simulation behavior or any earlier result.

The analyzer now exports `request_wait_s` from audited request receipts in
configuration summaries and the prespecified paired resource/time contrasts.
A separate phase summarizer joins the verified outcome index to the audited
ledger by protocol, batch, case, result and archive identities. It exports
all-attempt request-wait, tool-turn, protocol-return and whole-process intervals.

These intervals are not additive. Request waits include network, provider and
model-service work. Tool turns include interpreter and adapter work and can
contain nested helper requests. Neither pure simulation time nor internal
reasoning time is inferred by subtraction. Missing waits and unavailable tool
traces are not zero-filled; a known zero-request startup has zero request wait
but an unknown tool interval when no tool record exists.

## Verification

[validation.json](validation.json) binds the original 2,000-attempt aggregate
at `aaa3cdfc2e`, its published analysis and outcome index, and the updated
analysis sources. Reanalysis preserves every previous analysis field after
removing the new request-wait summaries and the changed analyzer identity.
The phase join covers all 2,000 attempts and 20 observed configurations.
The provider interruption retains its known request wait despite unknown usage;
the host startup retains its unknown native verdict and unavailable tool record.

Ten unit tests pass, including missingness, overlapping intervals, duplicate or
changed provenance, paired resampling and the full synthetic 2,700-case matrix:

```bash
python -m unittest tests.test_agent_evaluation_analysis tests.test_agent_evaluation_phases
```

The [manuscript instructions](../../paper/evaluation/README.md) give the final
phase-export command. The complete registered study remains unfinished.
Earlier published data, analysis artifacts and the bound working PDF remain
unchanged by this update; the final full-matrix analysis will use these fields.
