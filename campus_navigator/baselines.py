"""Baseline algorithms (Dijkstra, A*) used to judge Hill Climbing's routes.

These are the "future scope" comparison from the report, included now so the
repository can show *how often* and *by how much* Hill Climbing falls short.
"""

from __future__ import annotations

import heapq
from typing import Callable, Dict, Optional

from .graph import CampusGraph
from .heuristic import straight_line_distance
from .hill_climbing import GOAL_REACHED, SearchResult

NO_ROUTE = "no_route"


def _search(graph: CampusGraph, start: str, goal: str, h: Callable, name: str) -> SearchResult:
    for node_id in (start, goal):
        if node_id not in graph:
            raise KeyError(f"Unknown node id: {node_id!r}")

    best_cost: Dict[str, float] = {start: 0.0}
    parent: Dict[str, Optional[str]] = {start: None}
    frontier = [(h(graph, start, goal), 0.0, start)]
    closed = set()
    expanded = 0

    while frontier:
        _, cost, node = heapq.heappop(frontier)
        if node in closed:
            continue
        closed.add(node)
        expanded += 1
        if node == goal:
            path = []
            cursor: Optional[str] = node
            while cursor is not None:
                path.append(cursor)
                cursor = parent[cursor]
            path.reverse()
            return SearchResult(
                name, True, path, graph.path_distance(path), GOAL_REACHED,
                "Shortest route found.", [], expanded,
            )
        for nxt, w in graph.neighbours(node).items():
            new_cost = cost + w
            if nxt not in best_cost or new_cost < best_cost[nxt]:
                best_cost[nxt] = new_cost
                parent[nxt] = node
                heapq.heappush(frontier, (new_cost + h(graph, nxt, goal), new_cost, nxt))

    return SearchResult(name, False, [start], None, NO_ROUTE,
                        "No route exists between these locations.", [], expanded)


def dijkstra(graph: CampusGraph, start: str, goal: str) -> SearchResult:
    """Uninformed shortest path (heuristic fixed at zero)."""
    return _search(graph, start, goal, lambda g, n, t: 0.0, "dijkstra")


def a_star(graph: CampusGraph, start: str, goal: str) -> SearchResult:
    """A* with the admissible straight-line heuristic; returns a shortest path."""
    return _search(graph, start, goal, straight_line_distance, "a_star")
