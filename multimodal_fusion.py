from __future__ import annotations

from dataclasses import dataclass
from collections import defaultdict
from math import isfinite

from cargo_scan_consistency_lab import _finite_float


@dataclass(frozen=True)
class SensorObservation:
    channel: str
    observed_category: str
    confidence: float
    independent_group: str
    derived_from: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name, value in (("channel", self.channel), ("observed_category", self.observed_category),
                            ("independent_group", self.independent_group)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        confidence = _finite_float("confidence", self.confidence)
        if not 0.0 <= confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        object.__setattr__(self, "confidence", confidence)
        if not isinstance(self.derived_from, tuple) or any(
            not isinstance(source, str) or not source.strip() for source in self.derived_from
        ):
            raise ValueError("derived_from must be a tuple of non-empty source identifiers")
        if self.channel in self.derived_from:
            raise ValueError("a channel cannot depend on itself")

    def normalized_confidence(self) -> float:
        return float(self.confidence)


@dataclass(frozen=True)
class FusionResult:
    predicted_category: str | None
    support: float
    independent_groups: int
    conflicting_categories: tuple[str, ...]
    requires_review: bool
    conflicting_groups: tuple[str, ...] = ()


def _dependency_roots(observations: list[SensorObservation]) -> dict[str, str]:
    """Merge observations connected by declared dependency lineage.

    These lineage assertions are caller-supplied and are not authenticated.
    """
    parent: dict[str, str] = {}

    def find(value: str) -> str:
        parent.setdefault(value, value)
        if parent[value] != value:
            parent[value] = find(parent[value])
        return parent[value]

    def union(left: str, right: str) -> None:
        a, b = find(left), find(right)
        if a != b:
            low, high = sorted((a, b))
            parent[high] = low

    for observation in observations:
        find(observation.channel)
        union(observation.channel, observation.independent_group.strip())
        for upstream in observation.derived_from:
            union(observation.channel, upstream.strip())
    return {source: find(source) for source in list(parent)}


def fuse_category_observations(
    observations: list[SensorObservation],
    *,
    min_independent_groups: int = 2,
    min_support: float = 0.75,
) -> FusionResult:
    """Fuse categorical evidence without double-counting correlated channels.

    For each independent group, only the strongest observation for a category is
    retained. The function is intentionally transparent and does not represent
    a calibrated physical sensor model.
    """
    if isinstance(min_independent_groups, bool) or not isinstance(min_independent_groups, int) or min_independent_groups < 1:
        raise ValueError("min_independent_groups must be a positive integer")
    min_support = _finite_float("min_support", min_support)
    if not 0.0 <= min_support <= 1.0:
        raise ValueError("min_support must be between 0 and 1")
    if not isinstance(observations, list) or any(not isinstance(obs, SensorObservation) for obs in observations):
        raise ValueError("observations must be a list of SensorObservation values")
    if not observations:
        return FusionResult(None, 0.0, 0, (), True, ())

    roots = _dependency_roots(observations)
    best_by_group: dict[str, SensorObservation] = {}
    categories_by_group: dict[str, set[str]] = defaultdict(set)
    for obs in observations:
        group = roots[obs.channel]
        categories_by_group[group].add(obs.observed_category.strip().casefold())
        current = best_by_group.get(group)
        if current is None or obs.normalized_confidence() > current.normalized_confidence():
            best_by_group[group] = obs

    scores: dict[str, float] = defaultdict(float)
    for obs in best_by_group.values():
        scores[obs.observed_category.strip().casefold()] += obs.normalized_confidence()

    conflicting_groups = tuple(sorted(
        group for group, categories in categories_by_group.items() if len(categories) > 1
    ))
    total = sum(scores.values())
    if total <= 0:
        all_categories = set(scores)
        for group in conflicting_groups:
            all_categories.update(categories_by_group[group])
        return FusionResult(None, 0.0, len(best_by_group), tuple(sorted(all_categories)), True, conflicting_groups)

    predicted, raw = max(scores.items(), key=lambda kv: (kv[1], kv[0]))
    support = raw / total
    all_categories = set(scores)
    for group in conflicting_groups:
        all_categories.update(categories_by_group[group])
    conflicts = tuple(sorted(all_categories)) if len(all_categories) > 1 else ()

    requires_review = (
        len(best_by_group) < min_independent_groups
        or support < min_support
        or bool(conflicts)
        or bool(conflicting_groups)
    )
    return FusionResult(
        predicted_category=predicted,
        support=round(support, 6),
        independent_groups=len(best_by_group),
        conflicting_categories=conflicts,
        requires_review=requires_review,
        conflicting_groups=conflicting_groups,
    )


def declaration_consistent(
    declared_category: str,
    fusion: FusionResult,
) -> bool:
    if not isinstance(declared_category, str) or not declared_category.strip():
        raise ValueError("declared_category must be a non-empty string")
    if not isinstance(fusion, FusionResult):
        raise TypeError("fusion must be a FusionResult")
    return (
        fusion.predicted_category is not None
        and fusion.predicted_category == declared_category.strip().casefold()
        and not fusion.requires_review
    )


if __name__ == "__main__":
    sample = [
        SensorObservation("weight-profile", "textiles", 0.90, "physical"),
        SensorObservation("visual-classifier", "textiles", 0.85, "vision"),
    ]
    print(fuse_category_observations(sample))
