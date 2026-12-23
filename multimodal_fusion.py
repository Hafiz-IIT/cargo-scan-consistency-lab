from __future__ import annotations

from dataclasses import dataclass
from collections import defaultdict
import math


@dataclass(frozen=True)
class SensorObservation:
    channel: str
    observed_category: str
    confidence: float
    independent_group: str

    def __post_init__(self) -> None:
        for field, value in (
            ("channel", self.channel),
            ("observed_category", self.observed_category),
            ("independent_group", self.independent_group),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)):
            raise ValueError("confidence must be a finite number in [0, 1]")
        if not math.isfinite(self.confidence) or not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be a finite number in [0, 1]")

    def normalized_confidence(self) -> float:
        return float(self.confidence)


@dataclass(frozen=True)
class FusionResult:
    predicted_category: str | None
    support: float
    independent_groups: int
    conflicting_categories: tuple[str, ...]
    requires_review: bool
    within_group_conflicts: tuple[str, ...] = ()


def fuse_category_observations(
    observations: list[SensorObservation],
    *,
    min_independent_groups: int = 2,
    min_support: float = 0.75,
) -> FusionResult:
    """Fuse categorical evidence while retaining disagreements within groups.

    Each declared group contributes at most its strongest observation per
    category. If one group reports multiple categories, that disagreement is
    preserved and forces review rather than being hidden by selecting one
    strongest channel. Group labels are caller-supplied and not authenticated.
    The resulting support is a relative heuristic, not a calibrated probability.
    """
    if isinstance(min_independent_groups, bool) or not isinstance(min_independent_groups, int) or min_independent_groups < 1:
        raise ValueError("min_independent_groups must be an integer >= 1")
    if isinstance(min_support, bool) or not isinstance(min_support, (int, float)):
        raise ValueError("min_support must be a finite number in [0, 1]")
    if not math.isfinite(min_support) or not 0.0 <= min_support <= 1.0:
        raise ValueError("min_support must be a finite number in [0, 1]")
    if not observations:
        return FusionResult(None, 0.0, 0, (), True, ())

    best_by_group_category: dict[str, dict[str, float]] = defaultdict(dict)
    for obs in observations:
        group = obs.independent_group.strip().casefold()
        category = obs.observed_category.strip().casefold()
        confidence = obs.normalized_confidence()
        best_by_group_category[group][category] = max(
            best_by_group_category[group].get(category, 0.0),
            confidence,
        )

    scores: dict[str, float] = defaultdict(float)
    for category_scores in best_by_group_category.values():
        for category, confidence in category_scores.items():
            scores[category] += confidence

    within_group_conflicts = tuple(
        f"{group}:{','.join(sorted(categories))}"
        for group, categories in sorted(best_by_group_category.items())
        if len(categories) > 1
    )
    total = sum(scores.values())
    conflicts = tuple(sorted(scores)) if len(scores) > 1 else ()
    if total <= 0:
        return FusionResult(None, 0.0, len(best_by_group_category), conflicts, True, within_group_conflicts)

    predicted, raw = max(scores.items(), key=lambda kv: (kv[1], kv[0]))
    support = raw / total
    requires_review = (
        len(best_by_group_category) < min_independent_groups
        or support < min_support
        or bool(conflicts)
        or bool(within_group_conflicts)
    )
    return FusionResult(
        predicted_category=predicted,
        support=round(support, 6),
        independent_groups=len(best_by_group_category),
        conflicting_categories=conflicts,
        requires_review=requires_review,
        within_group_conflicts=within_group_conflicts,
    )


def declaration_consistent(
    declared_category: str,
    fusion: FusionResult,
) -> bool:
    return (
        isinstance(declared_category, str)
        and fusion.predicted_category is not None
        and fusion.predicted_category == declared_category.strip().casefold()
        and not fusion.requires_review
    )


if __name__ == "__main__":
    sample = [
        SensorObservation("weight-profile", "textiles", 0.90, "physical"),
        SensorObservation("visual-classifier", "textiles", 0.85, "vision"),
    ]
    print(fuse_category_observations(sample))
