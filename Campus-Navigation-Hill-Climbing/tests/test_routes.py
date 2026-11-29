"""Tests for the campus navigator.

TC-01 ... TC-08 correspond to the test cases proposed in Chapter 6 of the
project report. Run with:  python -m unittest discover -s tests -v
"""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from campus_navigator import (
    CampusGraph,
    CampusMapError,
    Location,
    UnknownLocationError,
    a_star,
    dijkstra,
    hill_climbing,
    load_campus,
)
from campus_navigator.analysis import evaluate_all_pairs, summarise
from campus_navigator.cli import main as cli_main
from campus_navigator.hill_climbing import DEAD_END, GOAL_REACHED, LOCAL_OPTIMUM

MAP_FILE = Path(__file__).resolve().parent.parent / "campus_map.json"


def make_graph(nodes, edges):
    """nodes: {id: (x, y)}   edges: [(a, b)] or [(a, b, distance)]"""
    g = CampusGraph()
    for node_id, (x, y) in nodes.items():
        g.add_location(Location(node_id, f"Place {node_id}", x, y))
    for edge in edges:
        g.add_path(*edge)
    return g


class TestHillClimbingCases(unittest.TestCase):
    def test_tc01_directly_reachable_goal(self):
        g = make_graph({"S": (0, 0), "G": (10, 0)}, [("S", "G")])
        r = hill_climbing(g, "S", "G")
        self.assertTrue(r.success)
        self.assertEqual(r.path, ["S", "G"])
        self.assertEqual(r.status, GOAL_REACHED)

    def test_tc02_start_equals_destination(self):
        g = make_graph({"S": (0, 0), "G": (10, 0)}, [("S", "G")])
        r = hill_climbing(g, "S", "S")
        self.assertTrue(r.success)
        self.assertEqual(r.path, ["S"])
        self.assertEqual(r.distance, 0)

    def test_tc03_unknown_start_location(self):
        g = load_campus(MAP_FILE)
        with self.assertRaises(UnknownLocationError):
            g.resolve("Moon Base")
        with redirect_stderr(io.StringIO()) as err, redirect_stdout(io.StringIO()):
            code = cli_main(["route", "Moon Base", "Library"])
        self.assertEqual(code, 2)
        self.assertIn("Unknown location", err.getvalue())

    def test_tc04_unknown_destination(self):
        g = load_campus(MAP_FILE)
        with self.assertRaises(UnknownLocationError):
            g.resolve("")
        with redirect_stderr(io.StringIO()) as err, redirect_stdout(io.StringIO()):
            code = cli_main(["route", "Library", "Narnia"])
        self.assertEqual(code, 2)
        self.assertIn("Unknown location", err.getvalue())

    def test_tc05_disconnected_destination(self):
        g = make_graph(
            {"A": (0, 0), "B": (10, 0), "X": (20, 0), "Y": (30, 0)},
            [("A", "B"), ("X", "Y")],
        )
        r = hill_climbing(g, "A", "Y")
        self.assertFalse(r.success)
        self.assertIsNone(r.distance)
        self.assertFalse(a_star(g, "A", "Y").success)  # truly no route exists

    def test_tc06_no_improving_neighbour_stops(self):
        # S is at distance 10 from G. Its only neighbour N is farther (20),
        # so Hill Climbing must stop even though S-N-G would work.
        g = make_graph(
            {"S": (0, 0), "N": (-10, 0), "G": (10, 0)},
            [("S", "N"), ("N", "G", 40)],
        )
        r = hill_climbing(g, "S", "G")
        self.assertFalse(r.success)
        self.assertEqual(r.status, LOCAL_OPTIMUM)
        self.assertEqual(r.path, ["S"])
        self.assertTrue(a_star(g, "S", "G").success)

    def test_tc07_lowest_heuristic_neighbour_selected(self):
        g = make_graph(
            {"S": (0, 0), "FAR": (30, 40), "NEAR": (80, 0), "MID": (50, 50), "G": (100, 0)},
            [("S", "FAR"), ("S", "NEAR"), ("S", "MID"), ("NEAR", "G"), ("MID", "G"), ("FAR", "G")],
        )
        r = hill_climbing(g, "S", "G")
        self.assertEqual(r.path[:2], ["S", "NEAR"])
        self.assertEqual(r.steps[0].chosen, "NEAR")

    def test_tc08_cycle_does_not_cause_revisits(self):
        # Triangle S-A-B plus goal far away: the search must terminate and
        # never repeat a node.
        g = make_graph(
            {"S": (0, 0), "A": (10, 0), "B": (10, 10), "G": (100, 100)},
            [("S", "A"), ("A", "B"), ("B", "S"), ("B", "G", 150)],
        )
        r = hill_climbing(g, "S", "G")
        self.assertEqual(len(r.path), len(set(r.path)))
        self.assertTrue(r.success)

    def test_dead_end_is_reported_separately_from_local_optimum(self):
        g = make_graph(
            {"S": (0, 0), "TRAP": (90, 0), "M": (50, 80), "G": (100, 0)},
            [("S", "TRAP", 200), ("S", "M"), ("M", "G")],
        )
        r = hill_climbing(g, "S", "G")
        self.assertFalse(r.success)
        self.assertEqual(r.status, DEAD_END)
        self.assertEqual(r.path, ["S", "TRAP"])
        self.assertTrue(a_star(g, "S", "G").success)

    def test_unknown_node_id_raises(self):
        g = make_graph({"S": (0, 0)}, [])
        with self.assertRaises(KeyError):
            hill_climbing(g, "S", "NOPE")


class TestBaselines(unittest.TestCase):
    def test_a_star_equals_dijkstra_on_every_pair(self):
        g = load_campus(MAP_FILE)
        ids = [l.id for l in g.locations]
        for s in ids:
            for t in ids:
                a, d = a_star(g, s, t), dijkstra(g, s, t)
                self.assertEqual(a.success, d.success)
                self.assertAlmostEqual(a.distance, d.distance, places=6, msg=f"{s}->{t}")

    def test_hill_climbing_never_beats_shortest_path(self):
        g = load_campus(MAP_FILE)
        ids = [l.id for l in g.locations]
        for s in ids:
            for t in ids:
                hc, best = hill_climbing(g, s, t), a_star(g, s, t)
                if hc.success:
                    self.assertGreaterEqual(hc.distance, best.distance - 1e-9)

    def test_returned_paths_use_real_edges(self):
        g = load_campus(MAP_FILE)
        for s in [l.id for l in g.locations]:
            for t in [l.id for l in g.locations]:
                r = hill_climbing(g, s, t)
                for a, b in zip(r.path, r.path[1:]):
                    self.assertIn(b, g.neighbours(a))


class TestRealMapBehaviour(unittest.TestCase):
    """Documented demo scenarios on the bundled campus_map.json."""

    def setUp(self):
        self.g = load_campus(MAP_FILE)

    def route(self, a, b):
        return hill_climbing(self.g, self.g.resolve(a), self.g.resolve(b))

    def test_easy_route_succeeds(self):
        r = self.route("Canteen", "Sports Ground")
        self.assertTrue(r.success)
        self.assertEqual(r.distance, 155)

    def test_parking_lot_trap_causes_dead_end(self):
        r = self.route("Main Gate", "Auditorium")
        self.assertFalse(r.success)
        self.assertEqual(r.status, DEAD_END)
        self.assertEqual(a_star(self.g, "MG", "AUD").distance, 340)

    def test_suboptimal_route_example(self):
        hc = self.route("Auditorium", "Canteen")
        best = a_star(self.g, "AUD", "CAN")
        self.assertTrue(hc.success)
        self.assertGreater(hc.distance, best.distance)

    def test_all_pairs_summary_is_consistent(self):
        s = summarise(evaluate_all_pairs(self.g))
        self.assertEqual(s["pairs"], s["optimal"] + s["suboptimal"] + s["failed"])
        self.assertEqual(s["pairs"], 90)


class TestMapValidation(unittest.TestCase):
    def write(self, data):
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(data, tmp)
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink)
        return tmp.name

    def test_bundled_map_is_valid_and_connected(self):
        self.assertTrue(load_campus(MAP_FILE).is_connected())

    def test_duplicate_id_rejected(self):
        path = self.write({"nodes": [{"id": "A", "name": "One", "x": 0, "y": 0},
                                     {"id": "A", "name": "Two", "x": 1, "y": 1}], "edges": []})
        with self.assertRaises(CampusMapError):
            load_campus(path)

    def test_undefined_neighbour_rejected(self):
        path = self.write({"nodes": [{"id": "A", "name": "One", "x": 0, "y": 0}],
                           "edges": [{"from": "A", "to": "Z"}]})
        with self.assertRaises(CampusMapError):
            load_campus(path)

    def test_distance_shorter_than_straight_line_rejected(self):
        path = self.write({"nodes": [{"id": "A", "name": "One", "x": 0, "y": 0},
                                     {"id": "B", "name": "Two", "x": 100, "y": 0}],
                           "edges": [{"from": "A", "to": "B", "distance": 50}]})
        with self.assertRaises(CampusMapError):
            load_campus(path)

    def test_missing_file_and_bad_json(self):
        with self.assertRaises(CampusMapError):
            load_campus("does_not_exist.json")
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        tmp.write("{not json")
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink)
        with self.assertRaises(CampusMapError):
            load_campus(tmp.name)

    def test_name_lookup_is_case_insensitive_with_suggestions(self):
        g = load_campus(MAP_FILE)
        self.assertEqual(g.resolve("  main GATE "), "MG")
        self.assertEqual(g.resolve("lib"), "LIB")
        with self.assertRaises(UnknownLocationError) as ctx:
            g.resolve("Libary")
        self.assertIn("Library", ctx.exception.suggestions)


class TestCli(unittest.TestCase):
    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli_main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_route_success_exit_code_zero(self):
        code, out, _ = self.run_cli("route", "Canteen", "Sports Ground")
        self.assertEqual(code, 0)
        self.assertIn("Canteen -> Sports Ground", out)

    def test_route_failure_exit_code_one(self):
        code, out, _ = self.run_cli("route", "Main Gate", "Auditorium", "--compare")
        self.assertEqual(code, 1)
        self.assertIn("a 340 m route exists", out)

    def test_bad_map_path_exit_code_two(self):
        code, _, err = self.run_cli("--map", "nope.json", "list")
        self.assertEqual(code, 2)
        self.assertIn("Map error", err)

    def test_analyze_runs(self):
        code, out, _ = self.run_cli("analyze")
        self.assertEqual(code, 0)
        self.assertIn("Pairs tested", out)


if __name__ == "__main__":
    unittest.main()
