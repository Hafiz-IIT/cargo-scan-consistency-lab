from __future__ import annotations

import json
from pathlib import Path
from statistics import mean, pstdev
from math import sqrt

from cargo_scan_consistency_lab import CargoRecord, compare
from synthetic_scenarios import generate_scenarios


def wilson_interval(successes: int, trials: int, *, z: float = 1.96):
    """Return a Wilson score interval for a binomial proportion."""
    if isinstance(successes, bool) or not isinstance(successes, int):
        raise ValueError("successes must be an integer")
    if isinstance(trials, bool) or not isinstance(trials, int) or trials < 0:
        raise ValueError("trials must be a non-negative integer")
    if successes < 0 or successes > trials:
        raise ValueError("successes must be between zero and trials")
    if isinstance(z, bool) or not isinstance(z, (int, float)) or not 0 < z < float("inf"):
        raise ValueError("z must be finite and positive")
    if trials == 0:
        return None
    p = successes / trials
    z2 = z * z
    denominator = 1.0 + z2 / trials
    center = (p + z2 / (2 * trials)) / denominator
    radius = z * sqrt(p * (1 - p) / trials + z2 / (4 * trials * trials)) / denominator
    return (max(0.0, center - radius), min(1.0, center + radius))


def classification_metrics(tp: int, fp: int, tn: int, fn: int) -> dict:
    for name, value in (("tp", tp), ("fp", fp), ("tn", tn), ("fn", fn)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")
    positives = tp + fn
    negatives = tn + fp
    predicted_positive = tp + fp
    precision = tp / predicted_positive if predicted_positive else None
    recall = tp / positives if positives else None
    specificity = tn / negatives if negatives else None
    f1 = (2 * precision * recall / (precision + recall)
          if precision is not None and recall is not None and precision + recall else None)
    return {
        "precision": precision, "recall": recall, "specificity": specificity,
        "false_positive_rate": fp / negatives if negatives else None,
        "f1": f1,
        "balanced_accuracy": (recall + specificity) / 2 if recall is not None and specificity is not None else None,
        "recall_wilson_95": wilson_interval(tp, positives),
        "specificity_wilson_95": wilson_interval(tn, negatives),
    }

def confusion_for_seed(seed: int, *, n: int, anomaly_rate: float, weight_tolerance: float, dimension_tolerance: float) -> dict:
    cases = generate_scenarios(n, seed=seed, anomaly_rate=anomaly_rate)
    tp = fp = tn = fn = 0
    for row in cases:
        declared = CargoRecord(**row["declared"])
        observed = CargoRecord(**row["observed"])
        truth = bool(row["anomaly_types"])
        predicted = bool(compare(declared, observed, weight_tolerance_ratio=weight_tolerance, dimension_tolerance_ratio=dimension_tolerance))
        if truth and predicted: tp += 1
        elif truth and not predicted: fn += 1
        elif predicted: fp += 1
        else: tn += 1
    return {"seed": seed, "n": n, "tp": tp, "fp": fp, "tn": tn, "fn": fn, **classification_metrics(tp, fp, tn, fn)}


def run_sensitivity(*, seeds: range = range(20), n_per_seed: int = 200, anomaly_rate: float = 0.25,
                    weight_tolerances: tuple[float, ...] = (0.03, 0.05, 0.10),
                    dimension_tolerances: tuple[float, ...] = (0.05, 0.10, 0.20)) -> dict:
    rows = []
    for wt in weight_tolerances:
        for dt in dimension_tolerances:
            per_seed = [confusion_for_seed(seed, n=n_per_seed, anomaly_rate=anomaly_rate,
                                           weight_tolerance=wt, dimension_tolerance=dt) for seed in seeds]
            tp = sum(x["tp"] for x in per_seed); fp = sum(x["fp"] for x in per_seed)
            tn = sum(x["tn"] for x in per_seed); fn = sum(x["fn"] for x in per_seed)
            metrics = classification_metrics(tp, fp, tn, fn)
            rows.append({"weight_tolerance_ratio": wt, "dimension_tolerance_ratio": dt,
                         "seed_count": len(per_seed), "cases_per_seed": n_per_seed,
                         "total_cases": len(per_seed) * n_per_seed,
                         "tp": tp, "fp": fp, "tn": tn, "fn": fn,
                         **metrics,
                         "mean_seed_recall": mean(x["recall"] for x in per_seed if x["recall"] is not None),
                         "seed_recall_sd": pstdev(x["recall"] for x in per_seed if x["recall"] is not None),
                         "per_seed": per_seed})
    return {"benchmark": "synthetic_sensor_threshold_sensitivity",
            "synthetic_only": True,
            "model_scope": "rule-based discrepancy detection; no calibrated scanner or operational data",
            "seed_start": seeds.start, "seed_stop_exclusive": seeds.stop, "seed_step": seeds.step,
            "n_per_seed": n_per_seed, "anomaly_rate": anomaly_rate,
            "rows": rows}


def main() -> None:
    result = run_sensitivity()
    out = Path("artifacts/synthetic_sensor_threshold_sensitivity.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {out} ({len(result['rows'])} threshold settings; synthetic only)")


if __name__ == "__main__":
    main()
