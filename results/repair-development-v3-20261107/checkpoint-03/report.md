# Repair v3: first three completed slots

This is an immutable development checkpoint, **not the final 30-slot comparison**.
The live campaign continues. Only completed BiPegTransfer round-0 B2/B3/B4
artifacts are included; later in-flight work is absent from this snapshot.

| Method | Parent on selected cases | Candidate | Acceptance |
|---|---:|---:|---|
| B2 | 6/7 | 5/7 | rejected |
| B3 | 6/7 | 5/7 | rejected |
| B4 | 6/7 | 5/7 | rejected |

All three original provider responses passed the independent model/usage audit.
Generation usage is **51,145 tokens** in these three requests, and 21 new
physical episodes used **676 simulator steps**. Every episode passed the raw
evidence audit; evaluation made no model requests. Each candidate retained the
known seed-4 failure and added a seed-5 failure, so the original P0 remains the
incumbent. These selected-case outcomes do not establish method effectiveness.

All 120 original bootstrap records and three prior failure confirmations were
rechecked. **No final-development slot has yet been evaluated in this archive**;
final success rates and full-campaign costs remain unknown. Missing later-slot
diagnostics in the [machine report](report.json) are expected for this checkpoint,
not newly observed policy failures. The updated reporter uses null final rates
until each full denominator is verified.

Raw evidence commit: `357904e22641b53a982c116b75389e6f23d627cf`. The [archive verification](archive-verification.json)
used commit `357904e22641b53a982c116b75389e6f23d627cf` and only its archived reporter/auditor, with no simulator
or HTTP modules imported. The running workspace was not used as evidence.
The separate stopped-v2 development cost of 55,530 tokens remains disclosed in
the [v3 protocol](../../../docs/repair-development-protocol-v3.md) and is not
included in the 51,145-token v3 checkpoint subtotal.
