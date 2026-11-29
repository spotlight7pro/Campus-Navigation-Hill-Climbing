"""Campus graph model: locations (nodes) and walkable paths (edges)."""

from __future__ import annotations

import difflib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


class CampusMapError(ValueError):
    """Raised when a campus map file or structure is invalid."""


class UnknownLocationError(KeyError):
    """Raised when a location name or id is not part of the campus map."""

    def __init__(self, query: str, suggestions: Optional[List[str]] = None):
        self.query = query
        self.suggestions = suggestions or []
        message = f"Unknown location: {query!r}"
        if self.suggestions:
            message += f". Did you mean: {', '.join(self.suggestions)}?"
        super().__init__(message)

    def __str__(self) -> str:  # KeyError would otherwise wrap the text in quotes
        return self.args[0]


@dataclass(frozen=True)
class Location:
    """A named place on campus with planar coordinates in metres."""

    id: str
    name: str
    x: float
    y: float


class CampusGraph:
    """Undirected weighted graph of campus locations.

    Edge weights are walking distances in metres. Every weight must be at
    least the straight-line distance between its endpoints; this keeps the
    straight-line heuristic *admissible*, which A* needs to be optimal.
    """

    def __init__(self) -> None:
        self._locations: Dict[str, Location] = {}
        self._adjacency: Dict[str, Dict[str, float]] = {}

    # ------------------------------------------------------------------ build
    def add_location(self, location: Location) -> None:
        if not location.id or not location.name:
            raise CampusMapError("Every location needs a non-empty id and name.")
        if location.id in self._locations:
            raise CampusMapError(f"Duplicate location id: {location.id!r}")
        if location.name.casefold() in {l.name.casefold() for l in self._locations.values()}:
            raise CampusMapError(f"Duplicate location name: {location.name!r}")
        self._locations[location.id] = location
        self._adjacency[location.id] = {}

    def add_path(self, a: str, b: str, distance: Optional[float] = None) -> None:
        """Add a two-way walkable path. ``distance`` defaults to straight-line."""
        for node_id in (a, b):
            if node_id not in self._locations:
                raise CampusMapError(f"Path refers to undefined location id: {node_id!r}")
        if a == b:
            raise CampusMapError(f"Self-loop on {a!r} is not allowed.")

        straight = math.dist(
            (self._locations[a].x, self._locations[a].y),
            (self._locations[b].x, self._locations[b].y),
        )
        if distance is None:
            distance = round(straight, 1)
        if distance <= 0:
            raise CampusMapError(f"Path {a}-{b} must have a positive distance.")
        if distance < straight - 0.5:
            raise CampusMapError(
                f"Path {a}-{b} has distance {distance} m, shorter than the straight-line "
                f"distance {straight:.1f} m between its endpoints. That is physically "
                "impossible and would make the heuristic inadmissible."
            )
        if b in self._adjacency[a] and self._adjacency[a][b] != distance:
            raise CampusMapError(f"Conflicting duplicate path {a}-{b}.")
        self._adjacency[a][b] = distance
        self._adjacency[b][a] = distance

    # ----------------------------------------------------------------- access
    @property
    def locations(self) -> List[Location]:
        return sorted(self._locations.values(), key=lambda l: l.name)

    @property
    def edges(self) -> List[Tuple[str, str, float]]:
        seen = set()
        result = []
        for a, neighbours in self._adjacency.items():
            for b, dist in neighbours.items():
                key = tuple(sorted((a, b)))
                if key not in seen:
                    seen.add(key)
                    result.append((key[0], key[1], dist))
        return sorted(result)

    def location(self, node_id: str) -> Location:
        return self._locations[node_id]

    def neighbours(self, node_id: str) -> Dict[str, float]:
        return self._adjacency[node_id]

    def __contains__(self, node_id: object) -> bool:
        return node_id in self._locations

    def __len__(self) -> int:
        return len(self._locations)

    def resolve(self, query: str) -> str:
        """Turn a user-typed id or name into a node id (case-insensitive)."""
        if query is None or not str(query).strip():
            raise UnknownLocationError("(blank)")
        text = str(query).strip().casefold()
        for loc in self._locations.values():
            if text in (loc.id.casefold(), loc.name.casefold()):
                return loc.id
        names = [l.name for l in self._locations.values()]
        close = difflib.get_close_matches(str(query).strip(), names, n=3, cutoff=0.5)
        raise UnknownLocationError(str(query).strip(), close)

    def name_of(self, node_id: str) -> str:
        return self._locations[node_id].name

    def path_distance(self, path: Iterable[str]) -> float:
        path = list(path)
        return round(sum(self._adjacency[a][b] for a, b in zip(path, path[1:])), 1)

    def is_connected(self) -> bool:
        if not self._locations:
            return True
        start = next(iter(self._locations))
        stack, seen = [start], {start}
        while stack:
            for nxt in self._adjacency[stack.pop()]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return len(seen) == len(self._locations)


def load_campus(path: "str | Path") -> CampusGraph:
    """Load and validate a campus map from a JSON file."""
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise CampusMapError(f"Map file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise CampusMapError(f"Map file is not valid JSON: {exc}") from exc

    if not isinstance(data, dict) or "nodes" not in data or "edges" not in data:
        raise CampusMapError("Map JSON must contain 'nodes' and 'edges' lists.")

    graph = CampusGraph()
    for entry in data["nodes"]:
        try:
            graph.add_location(
                Location(str(entry["id"]), str(entry["name"]), float(entry["x"]), float(entry["y"]))
            )
        except CampusMapError:
            raise
        except (KeyError, TypeError, ValueError) as exc:
            raise CampusMapError(f"Bad node entry {entry!r}: {exc}") from exc
    for entry in data["edges"]:
        try:
            graph.add_path(str(entry["from"]), str(entry["to"]), entry.get("distance"))
        except CampusMapError:
            raise
        except (KeyError, TypeError) as exc:
            raise CampusMapError(f"Bad edge entry {entry!r}: {exc}") from exc
    return graph
