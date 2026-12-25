# Evaluation

## Research question
How should declared and physical-side evidence be compared before an automated trade system authorizes downstream action?

## Metrics
- Mismatch sensitivity
- False-alarm rate
- Tolerance robustness
- Severity calibration
- Review-trigger rate

## Falsification criteria
- Large weight/category discrepancies are missed.
- Tolerance settings are ignored.
- Detected discrepancies fail to trigger review.


## Statistical reporting

The synthetic threshold sweep now reports precision, recall, specificity, false-positive rate, F1, balanced accuracy, Wilson 95% intervals for recall and specificity, and per-seed confusion metrics. Undefined denominators remain null rather than being silently converted to zero. The intervals quantify binomial sampling uncertainty under the generated synthetic cases; they do not account for simulator misspecification or operational distribution shift. The normalized sensor support score is a transparent heuristic, not a calibrated probability.
