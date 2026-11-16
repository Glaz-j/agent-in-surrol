# Manual trace review: two NeedleRegrasp scenes

This review covers all eight unsuccessful episodes in this complete 30-episode batch. It is a descriptive review of seeds 871002 and 871003, not a full-suite ranking or a counterfactual experiment. The [batch audit](audit.json) records 22 native successes, eight native failures and no infrastructure failures. All eight failed episodes returned normally before the environment horizon.

The [machine-readable annotations](cause-review.json) bind each observation to sealed source hashes and exact trace locations. The publication validator checked full failed-case coverage, native verdicts, source hashes, JSON pointers, source lines and remaining-step counts against the [evidence archive](evidence.tar.gz). These checks establish provenance, not causal identification.

| Scene | Configuration | Environment steps used / remaining | Observed terminal behavior |
|---|---|---|---|
| 871002 | CaP low | 21 / 29 | Receiver remains empty after the local lift; policy returns |
| 871002 | CaP medium | 36 / 14 | Neither arm holds after donor release; later motion does not complete the task |
| 871002 | CaP high | 24 / 26 | Local recovery hover exhausts its four-step limit without reaching the target; policy returns |
| 871002 | CodeAct low | 38 / 12 | Recovery repeats an ineffective target, with unchanged residual distance |
| 871002 | CodeAct medium | 32 / 18 | Recovery approach remains unreached after nine steps; no grasp is recovered |
| 871003 | CaP low | 23 / 27 | Receiver reclosure does not establish a grasp; policy returns |
| 871003 | CaP medium | 23 / 27 | Local lift reaches its geometric target but holding remains false |
| 871003 | CaP high | 22 / 28 | Local lift reaches its geometric target but holding remains false |

## Interpretation supported by these traces

After donor release, both arms report `holding=false` in all eight failed cases. Several generated programs explicitly inspect state, retry an approach or attempt recovery. Their failures therefore cannot be explained simply by claiming that CaP has no code-internal feedback. None of these eight failures is an exhausted whole-episode step budget, syntax exception or provider fault.

A motion returning `reached=true` does not establish grasp or task success. Conversely, an intermediate `reached=false` can be followed by a successful local retry. Use the native task verdict for episode success, and retain intermediate events separately.

The successful PyRUA-high attempt on scene 871002 also reports `grasp_constraint=false` when closing the receiver before donor release. It obtains a receiver grasp after release and completes the task. This negative control rules out using the pre-release constraint flag alone as proof of handoff failure. The trace references are included in the JSON annotations.

Grasp geometry, pitch, release timing and local movement limits have not been experimentally isolated. No test feedback changed the frozen prompts or policies, and no failed formal attempt was replaced by a diagnostic rerun.

## Rebuild the provenance checks

```bash
python scripts/publish_agent_evaluation_cause_review.py \
  --batch results/agent-evaluation-formal-v1-20261117/batches/batch_004_B0 \
  --draft results/agent-evaluation-formal-v1-20261117/batches/batch_004_B0/cause-review.json \
  --out NEW_REVALIDATED_REVIEW.json
```

Revalidation checks the same annotations against the archive. Its output provenance identifies the supplied input file, so the output is not expected to be byte-identical to the first publication.
