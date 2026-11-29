"""Campus Navigation Using Hill Climbing.

A small AI project that models a campus as a weighted graph and finds routes
with Hill Climbing (a greedy local search), with A* and Dijkstra included as
baselines so the limits of Hill Climbing can be measured, not just described.
"""

from .graph import (
    CampusGraph,
    CampusMapError,
    Location,
    UnknownLocationError,
    load_campus,
)
from .heuristic import straight_line_distance
from .hill_climbing import SearchResult, hill_climbing
from .baselines import a_star, dijkstra

__version__ = "1.0.0"

__all__ = [
    "CampusGraph",
    "CampusMapError",
    "Location",
    "SearchResult",
    "UnknownLocationError",
    "a_star",
    "dijkstra",
    "hill_climbing",
    "load_campus",
    "straight_line_distance",
]
