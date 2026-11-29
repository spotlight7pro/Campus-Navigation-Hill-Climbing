"""Hill Climbing route search (steepest-ascent / greedy local search).

Implements the pseudocode from the project report (Section 4.5):

    current <- start;  path <- [start];  visited <- {start}
    while current != goal:
        candidates <- unvisited neighbours of current
        if none:                          stop: dead end
        next <- candidate with smallest h
        if h(next) >= h(current):         stop: no improving move
        move to next

It is a *local* search. It never backtracks, so it can stop at a dead end or
local optimum even when a route exists, and a route it does find is not
guaranteed to be the shortest. The result object says which of these happened.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Optional

from .graph import CampusGraph
from .heuristic import straight_line_distance

Heuristic = Callable[[CampusGraph, str, str], float]

GOAL_REACHED = "goal_reached"
DEAD_END = "dead_end"
LOCAL_OPTIMUM = "local_optimum"


@dataclass
class Step:
    """One decision made by the search (for explanation / verbose output)."""

    current: str
    h_current: float
    candidates: List[tuple]  # (node_id, h_value), sorted best first
    chosen: Optional[str]


@dataclass
class SearchResult:
    algorithm: str
    success: bool
    path: List[str]
    distance: Optional[float]  # walking distance of `path` in metres
    status: str
    message: str
    steps: List[Step] = field(default_factory=list)
    nodes_expanded: int = 0


def hill_climbing(
    graph: CampusGraph,
    start: str,
    goal: str,
    heuristic: Heuristic = straight_line_distance,
) -> SearchResult:
    """Run Hill Climbing from ``start`` to ``goal`` (both are node ids)."""
    for node_id in (start, goal):
        if node_id not in graph:
            raise KeyError(f"Unknown node id: {node_id!r}")

    current = start
    path = [start]
    visited = {start}
    steps: List[Step] = []

    while current != goal:
        h_current = heuristic(graph, current, goal)
        candidates = sorted(
            (
                (n, heuristic(graph, n, goal))
                for n in graph.neighbours(current)
                if n not in visited
            ),
            key=lambda item: (item[1], item[0]),  # deterministic tie-break
        )

        if not candidates:
            steps.append(Step(current, h_current, [], None))
            return SearchResult(
                "hill_climbing", False, path, None, DEAD_END,
                f"Dead end at {graph.name_of(current)}: no unvisited neighbours left. "
                "Hill Climbing cannot backtrack, so no route was found by this search.",
                steps, len(path),
            )

        best, h_best = candidates[0]
        if h_best >= h_current:
            steps.append(Step(current, h_current, candidates, None))
            return SearchResult(
                "hill_climbing", False, path, None, LOCAL_OPTIMUM,
                f"Stuck at {graph.name_of(current)}: no neighbour is closer to the destination "
                f"(best neighbour {h_best:.0f} m vs current {h_current:.0f} m). "
                "This is a local optimum; a route may still exist.",
                steps, len(path),
            )

        steps.append(Step(current, h_current, candidates, best))
        current = best
        visited.add(current)
        path.append(current)

    return SearchResult(
        "hill_climbing", True, path, graph.path_distance(path), GOAL_REACHED,
        "Destination reached (heuristic route; not guaranteed to be the shortest).",
        steps, len(path),
    )
