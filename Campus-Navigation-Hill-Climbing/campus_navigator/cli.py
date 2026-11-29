"""Command-line interface for the campus navigator."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .analysis import evaluate_all_pairs, summarise
from .baselines import a_star, dijkstra
from .graph import CampusGraph, CampusMapError, UnknownLocationError, load_campus
from .hill_climbing import SearchResult, hill_climbing

DEFAULT_MAP = Path(__file__).resolve().parent.parent / "campus_map.json"


def format_path(graph: CampusGraph, path: List[str]) -> str:
    return " -> ".join(graph.name_of(n) for n in path)


def print_result(graph: CampusGraph, result: SearchResult, verbose: bool = False) -> None:
    label = {"hill_climbing": "Hill Climbing", "a_star": "A*", "dijkstra": "Dijkstra"}[result.algorithm]
    print(f"[{label}]")
    if verbose and result.steps:
        for i, step in enumerate(result.steps, 1):
            cands = ", ".join(f"{graph.name_of(n)} (h={h:.0f})" for n, h in step.candidates) or "none"
            move = graph.name_of(step.chosen) if step.chosen else "STOP"
            print(f"  step {i}: at {graph.name_of(step.current)} (h={step.h_current:.0f}) "
                  f"| candidates: {cands} | move: {move}")
    if result.success:
        print(f"  Route    : {format_path(graph, result.path)}")
        print(f"  Distance : {result.distance:g} m")
    else:
        print(f"  No route found. Partial path: {format_path(graph, result.path)}")
    print(f"  Note     : {result.message}")


def cmd_list(graph: CampusGraph, _args) -> int:
    print(f"{len(graph)} locations, {len(graph.edges)} paths\n")
    for loc in graph.locations:
        nbrs = ", ".join(f"{graph.name_of(n)} ({d:g} m)" for n, d in sorted(graph.neighbours(loc.id).items()))
        print(f"  [{loc.id:>3}] {loc.name:<16} connects to: {nbrs}")
    return 0


def cmd_route(graph: CampusGraph, args) -> int:
    try:
        start, goal = graph.resolve(args.start), graph.resolve(args.goal)
    except UnknownLocationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    hc = hill_climbing(graph, start, goal)
    print(f"From {graph.name_of(start)} to {graph.name_of(goal)}\n")
    print_result(graph, hc, args.verbose)

    if args.compare:
        print()
        best = a_star(graph, start, goal)
        print_result(graph, best)
        print()
        print_result(graph, dijkstra(graph, start, goal))
        print()
        if hc.success and best.success:
            extra = hc.distance - best.distance
            verdict = "matches the shortest route" if extra <= 1e-9 else \
                f"is {extra:g} m ({extra / best.distance * 100:.1f}%) longer than the shortest route"
            print(f"Comparison: Hill Climbing {verdict}.")
        elif best.success:
            print(f"Comparison: Hill Climbing failed, but a {best.distance:g} m route exists.")

    if args.plot:
        from .visualize import plot_campus
        best = a_star(graph, start, goal)
        plot_campus(graph, args.plot, hc.path, best.path if best.success else None,
                    f"{graph.name_of(start)} to {graph.name_of(goal)}")
        print(f"\nMap image saved to {args.plot}")
    return 0 if hc.success else 1


def cmd_analyze(graph: CampusGraph, args) -> int:
    outcomes = evaluate_all_pairs(graph)
    s = summarise(outcomes)
    print("Hill Climbing vs A* over every start/destination pair")
    print("-" * 54)
    print(f"  Pairs tested                : {s['pairs']}")
    print(f"  Found the shortest route    : {s['optimal']} ({s['optimal_rate']}%)")
    print(f"  Found a longer route        : {s['suboptimal']} "
          f"(avg +{s['avg_extra_percent_when_suboptimal']}% distance)")
    print(f"  Failed (stuck / dead end)   : {s['failed']}")
    print(f"  Overall success rate        : {s['success_rate']}%")
    if args.details:
        print("\nProblem cases:")
        for o in outcomes:
            if o.category == "optimal":
                continue
            tag = f"+{o.extra_percent}%" if o.category == "suboptimal" else o.status
            print(f"  {graph.name_of(o.start):<15} -> {graph.name_of(o.goal):<15} "
                  f"{o.category:<10} ({tag})  HC path: {format_path(graph, o.hc_path)}")
    return 0


def cmd_plot(graph: CampusGraph, args) -> int:
    from .visualize import plot_campus
    plot_campus(graph, args.output, title="Campus map (edge labels = walking distance in metres)")
    print(f"Map image saved to {args.output}")
    return 0


def cmd_interactive(graph: CampusGraph, _args) -> int:
    print("Campus Navigation using Hill Climbing  (type 'quit' to exit, 'list' to show places)\n")
    while True:
        try:
            raw_start = input("Start location : ").strip()
            if raw_start.lower() in {"quit", "exit", "q"}:
                break
            if raw_start.lower() == "list":
                cmd_list(graph, None)
                continue
            raw_goal = input("Destination    : ").strip()
            if raw_goal.lower() in {"quit", "exit", "q"}:
                break
        except (EOFError, KeyboardInterrupt):
            print()
            break
        ns = argparse.Namespace(start=raw_start, goal=raw_goal, compare=True, verbose=True, plot=None)
        cmd_route(graph, ns)
        print()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="campus_navigator",
        description="Campus navigation using Hill Climbing (with A*/Dijkstra comparison).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--map", default=str(DEFAULT_MAP), help="path to campus map JSON file")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("list", help="list campus locations and paths")

    r = sub.add_parser("route", help="find a route between two locations")
    r.add_argument("start", help="start location (name or id)")
    r.add_argument("goal", help="destination (name or id)")
    r.add_argument("--compare", action="store_true", help="also run A* and Dijkstra")
    r.add_argument("--verbose", "-v", action="store_true", help="show each Hill Climbing step")
    r.add_argument("--plot", metavar="FILE.png", help="save a map image with the routes drawn")

    a = sub.add_parser("analyze", help="evaluate Hill Climbing on every pair of locations")
    a.add_argument("--details", action="store_true", help="list every non-optimal pair")

    p = sub.add_parser("plot", help="draw the campus map to an image")
    p.add_argument("--output", "-o", default="campus_map.png")

    sub.add_parser("interactive", help="prompt for start and destination (default)")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        graph = load_campus(args.map)
    except CampusMapError as exc:
        print(f"Map error: {exc}", file=sys.stderr)
        return 2

    handlers = {"list": cmd_list, "route": cmd_route, "analyze": cmd_analyze,
                "plot": cmd_plot, "interactive": cmd_interactive, None: cmd_interactive}
    try:
        return handlers[args.command](graph, args)
    except RuntimeError as exc:  # e.g. matplotlib missing
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
