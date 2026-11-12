# Diagnosis: pre-observation outcome prediction scores

| Branch | Within-stage position | Observations | Updated NLL | Stage-prior NLL | Uniform NLL | Updated Brier | Stage-prior Brier |
|---|---|---:|---:|---:|---:|---:|---:|
| A | all | 12 | 1.2051 | 1.1709 | 1.3863 | 0.7559 | 0.7177 |
| A | first | 6 | 0.8347 | 0.8347 | 1.3863 | 0.4770 | 0.4770 |
| A | later | 6 | 1.5755 | 1.5071 | 1.3863 | 1.0347 | 0.9584 |
| joint | all | 12 | 1.3593 | 1.3030 | 1.3863 | 0.8091 | 0.7533 |
| joint | first | 6 | 1.0371 | 1.0371 | 1.3863 | 0.5802 | 0.5802 |
| joint | later | 6 | 1.6814 | 1.5688 | 1.3863 | 1.0380 | 0.9264 |
| stack | all | 6 | 1.0711 | 1.0711 | 1.3863 | 0.6514 | 0.6514 |
| stack | first | 6 | 1.0711 | 1.0711 | 1.3863 | 0.6514 | 0.6514 |

- Exploratory scoring of previously recorded development predictions; no refitting, candidate changes or new executions.
- Updated uses the recorded posterior before each observation; stage_prior reuses the original prior of that stage and program with the same likelihoods and actually selected experiment.
- Stage-prior scoring is an offline prediction comparator on the chosen experiments, not a replay of a different experiment-selection policy.
- Negative log likelihood uses natural logarithms; Brier is the sum of squared errors across four paired outcomes (00, 01, 10, 11). Lower is better for both.
- Uniform predicts one quarter for each paired outcome; it is a reference distribution, not a robot controller or repair baseline.
- First observations cannot benefit from within-stage posterior updating; stack resets after its single active pair, leaving no later observations.
- Chosen experiments are adaptive, branches share scenes, and each group is small. These descriptive proper scores do not establish calibration, causal attribution accuracy, or significance.
- No ground-truth physical cause labels are available here. Even better outcome predictions would not establish correct identification of a physical failure cause.
