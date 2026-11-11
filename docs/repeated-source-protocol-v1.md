# Repeated native source programs

Before opening any new confirmation scenes, freeze source programs from native
generation seeds 1 and 2 in `runs/astra-paired-200-20261107`. These two seeds are
chosen by index, without candidate screening. Each cohort includes all ten tasks,
irrespective of source success. The original seed-zero pilot bundle remains
unchanged and is the third source cohort. These are separately generated programs
under different initial task states, not identical-prompt sampling replicates.

The full original 200-episode paired study is independently re-audited before
extraction. The extractor requires all 100 valid pairs, verifies every archived
evidence file for each selected source, and retains the exact original transcript
bytes. Verification binds the entire ordered assistant sequence to that audited
transcript, retaining source outcomes, full native settings and token costs.
It uses a separate schema and never weakens the seed-zero validator.

Source creation and replay are distinct costs: count each actual model request
once, even if its program is used by many methods. The original 200-episode
study includes source generation but also tools-control runs; report both the
selected-source construction subtotal and the full study subtotal without
adding the former again to the latter. No new model requests are made by this
extraction. Source seeds 0-9 are historically exposed development contexts.

The next gate is native source replay and a common ten-task measurement adapter.
PSM motion interventions may transfer to the six PSM tasks; ECM tasks have a
different API and require explicit handling. ActiveTrack retains its native
500-step survival horizon and must not be presented as a shortened completion
task. Only reviewed physical perturbations may be extended to additional tasks.
Independent evaluation seed selection and algorithm freezing remain separate
requirements; creating these bundles alone does not satisfy confirmation.

## Native replay gate completed

Both frozen cohorts pass all twenty source-scene replays. The independent audit
matches initial scene, observation, image and ActiveTrack trajectory hashes,
the complete ordered assistant sequence, native primitive-call ledger (excluding
wall-clock timestamps/durations), success verdict and consumed environment
steps. All twenty source programs succeed, as they did in their original runs.
ActiveTrack retains all 500 steps in each cohort. The original study did not
record every physics action, so this gate certifies primitive-call parity rather
than exact low-level action-byte equality. See `cohort-parity-final-audit.json`.

Six source-bundle tests additionally reject missing tasks, rehashed response or
transcript edits, source-seed relabeling and altered source-generation costs.
The first partial audit (13/20, no errors) is retained as a checkpoint; the final
audit covers 20/20. Repeated-source independent performance is still unevaluated.
