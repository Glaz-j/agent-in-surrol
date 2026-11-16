# Failed contact-target refresh: frozen 24-attempt screen

All **12 applications compile**. The published plan reserves **24 native
attempts and zero model calls**: three source-100 programs, clean/fault pairs,
and four fixed controllers. No outcomes are available at this freeze.

| Controller | Missing-grasp regrasp | Fresh target after failed contact descent |
|---|---|---|
| endpoint | Off | Off |
| tracked_endpoint | Off | On |
| regrasp | On | Off |
| regrasp_tracked_endpoint | On | On |

The source actions, xy binding policy, monitor locations, native 50-step horizon
and step 22–24 fault are unchanged. The new endpoint rule uses existing public
observations only; it adds no state queries and changes no speed, orientation,
tolerance, step cap or stored source variable. When its local contact-descent
association does not apply, the old endpoint remains unchanged.

The [protocol](../../docs/recovery-contact-refresh-screen-v1.md) defines full
runtime and historical baseline parity checks, all cost accounting and a gate
against the stronger fixed regrasp. These are exposed development cases and
hand-written mechanisms, not an independent test or learned contribution.
Three focused rule tests pass. Full robot execution is required before drawing
efficacy conclusions. The [manifest](../../runs/recovery-contact-refresh-screen-v1-20261116/manifest.json)
binds all code, applications, source proofs, limits and the complete schedule.
