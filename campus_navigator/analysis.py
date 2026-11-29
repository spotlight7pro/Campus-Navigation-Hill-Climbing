"""Evaluate Hill Climbing against A* over every start/destination pair."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from .baselines import a_star
from .graph import CampusGraph
from .hill_climbing import hill_climbing


@dataclass
class PairOutcome:
    start: str
    goal: str
    category: str  # "optimal" | "suboptimal" | "failed"
    status: str
    hc_path: List[str]
    hc_distance: float | None
    best_distance: float | None
    extra_percent: float | None


def evaluate_all_pairs(graph: CampusGraph) -> List[PairOutcome]:
    outcomes: List[PairOutcome] = []
    ids = [loc.id for loc in graph.locations]
    for s in ids:
        for t in ids:
            if s == t:
                continue
            hc = hill_climbing(graph, s, t)
            best = a_star(graph, s, t)
            if not best.success:
                continue  # unreachable pair: nothing to compare against
            if not hc.success:
                outcomes.append(PairOutcome(s, t, "failed", hc.status, hc.path, None,
                                            best.distance, None))
            elif hc.distance > best.distance + 1e-9:
                extra = (hc.distance - best.distance) / best.distance * 100
                outcomes.append(PairOutcome(s, t, "suboptimal", hc.status, hc.path,
                                            hc.distance, best.distance, round(extra, 1)))
            else:
                outcomes.append(PairOutcome(s, t, "optimal", hc.status, hc.path,
                                            hc.distance, best.distance, 0.0))
    return outcomes


def summarise(outcomes: List[PairOutcome]) -> dict:
    total = len(outcomes)
    counts = {k: sum(1 for o in outcomes if o.category == k)
              for k in ("optimal", "suboptimal", "failed")}
    found = counts["optimal"] + counts["suboptimal"]
    extras = [o.extra_percent for o in outcomes if o.category == "suboptimal"]
    return {
        "pairs": total,
        **counts,
        "success_rate": round(found / total * 100, 1) if total else 0.0,
        "optimal_rate": round(counts["optimal"] / total * 100, 1) if total else 0.0,
        "avg_extra_percent_when_suboptimal": round(sum(extras) / len(extras), 1) if extras else 0.0,
    }
