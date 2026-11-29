"""Heuristic module: estimated remaining distance h(n) from a node to the goal."""

from __future__ import annotations

import math

from .graph import CampusGraph


def straight_line_distance(graph: CampusGraph, node_id: str, goal_id: str) -> float:
    """Euclidean (as-the-crow-flies) distance in metres between two locations.

    Because every walking path is at least as long as the straight line
    between its endpoints (enforced when the map is loaded), this heuristic
    never overestimates the true remaining distance.
    """
    a, b = graph.location(node_id), graph.location(goal_id)
    return math.dist((a.x, a.y), (b.x, b.y))
