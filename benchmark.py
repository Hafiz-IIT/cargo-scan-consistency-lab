from __future__ import annotations

import json
from pathlib import Path
from statistics import mean, pstdev

from cargo_scan_consistency_lab import CargoRecord, compare
from synthetic_scenarios import generate_scenarios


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
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    return {"seed": seed, "n": n, "tp": tp, "fp": fp, "tn": tn, "fn": fn, "precision": precision, "recall": recall}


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
            precision = tp / (tp + fp) if tp + fp else None
            recall = tp / (tp + fn) if tp + fn else None
            rows.append({"weight_tolerance_ratio": wt, "dimension_tolerance_ratio": dt,
                         "seed_count": len(per_seed), "cases_per_seed": n_per_seed,
                         "total_cases": len(per_seed) * n_per_seed,
                         "tp": tp, "fp": fp, "tn": tn, "fn": fn,
                         "precision": precision, "recall": recall,
                         "mean_seed_recall": mean(x["recall"] for x in per_seed if x["recall"] is not None),
                         "seed_recall_sd": pstdev(x["recall"] for x in per_seed if x["recall"] is not None)})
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
