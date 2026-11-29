# Campus Navigation Using Hill Climbing

An AI project that models a university campus as a weighted graph and finds a
walking route between two places using **Hill Climbing**, a greedy local-search
algorithm. To keep the project honest, it also runs **A\*** and **Dijkstra** on the same map,
so you can see exactly *when* and *by how much* Hill Climbing falls short.

> B.Tech in Computer Science and Engineering, 5th Semester, Section C, AI course project.
> The full project report is in [`docs/report/`](docs/report/).

![Campus map](docs/campus_map.png)

## Why this project is interesting

Hill Climbing is simple and fast, but it is a *local* search: it only looks at
the neighbours of where it currently stands and never backtracks. This project
does not hide that. It **measures** it:

| Result on the bundled map (90 start/destination pairs) | Count |
| --- | --- |
| Hill Climbing found the **shortest** route | 64 (71.1%) |
| Hill Climbing found a **longer** route (avg. +27.3% distance) | 5 |
| Hill Climbing **failed** (dead end or local optimum) although a route exists | 21 |
| A\* / Dijkstra found the shortest route | 90 / 90 |

Reproduce this with `python main.py analyze`. Full output is in
[`docs/test_results.md`](docs/test_results.md).

### Example: Hill Climbing walks into a dead end

```text
$ python main.py route "Main Gate" Auditorium --compare -v

[Hill Climbing]
  step 1: at Main Gate (h=300) | candidates: Library (h=212), Admin Block (h=231), Hostel (h=278) | move: Library
  step 2: at Library (h=212)   | candidates: Parking Lot (h=54), CSE Department (h=104), Canteen (h=153) | move: Parking Lot
  step 3: at Parking Lot (h=54) | candidates: none | move: STOP
  No route found. Partial path: Main Gate -> Library -> Parking Lot

[A*]
  Route    : Main Gate -> Library -> CSE Department -> Auditorium
  Distance : 340 m

Comparison: Hill Climbing failed, but a 340 m route exists.
```

The Parking Lot *looks* closest to the Auditorium as the crow flies (54 m), but
the only road out of it leads back to the Library. Hill Climbing cannot
backtrack, so it is stuck. ([picture](docs/example_dead_end.png))

## How it works

The campus is a graph `G = (V, E)`. Each location is a node with `(x, y)`
coordinates in metres, and each walkable path is an edge with a walking distance.

* **Heuristic** `h(n)`: straight-line distance from node `n` to the destination.
* **Hill Climbing** (steepest ascent, as in report Section 4.5): from the current node, look
  at the *unvisited* neighbours, pick the one with the smallest `h`, and move
  there only if it is strictly closer to the goal than where we are. Stop when
  the goal is reached, there is no neighbour left (dead end), or no neighbour
  improves (local optimum).
* **A\* and Dijkstra** are included purely as a yardstick.

```mermaid
flowchart TD
    A[Start: user gives start and destination] --> B{Both locations valid?}
    B -- no --> X[Show error and suggestions]
    B -- yes --> C[current = start, visited = start]
    C --> D{current == destination?}
    D -- yes --> OK[Return route]
    D -- no --> E[Candidates = unvisited neighbours]
    E --> F{Any candidates?}
    F -- no --> DE[Stop: dead end]
    F -- yes --> G[best = candidate with lowest h]
    G --> H{h best < h current?}
    H -- no --> LO[Stop: local optimum]
    H -- yes --> I[Move to best, add to path]
    I --> D
```

## Quick start

Requires **Python 3.9+**. The core program has **no third-party dependencies**.

```bash
git clone https://github.com/<your-username>/Campus-Navigation-Hill-Climbing.git
cd Campus-Navigation-Hill-Climbing

python main.py list                                   # show all locations and paths
python main.py route "Main Gate" "Auditorium"         # Hill Climbing route
python main.py route "Main Gate" "Auditorium" -v --compare   # step-by-step + A*/Dijkstra
python main.py analyze --details                      # evaluate every start/destination pair
python main.py                                        # interactive mode
```

Location names are case-insensitive, ids such as `MG` also work, and typos get
suggestions (`audtorium` gives *Did you mean: Auditorium?*).

Exit codes: `0` route found, `1` Hill Climbing could not find a route, `2` invalid input or map.

### Optional: draw maps

```bash
pip install -r requirements.txt           # installs matplotlib
python main.py plot -o campus_map.png
python main.py route "Auditorium" "Canteen" --plot route.png
```

Red dashed = Hill Climbing, green = shortest (A\*). See
[`docs/example_suboptimal.png`](docs/example_suboptimal.png) for a case where Hill
Climbing succeeds but takes a longer way round.

## Use your own campus

Edit [`campus_map.json`](campus_map.json). The bundled map is **illustrative**, based on the
example locations in the report, so replace it with your real campus data.

```json
{
  "nodes": [{"id": "MG", "name": "Main Gate", "x": 0, "y": 0}],
  "edges": [{"from": "MG", "to": "LIB", "distance": 100}]
}
```

* `x`, `y` are metres on any local grid (read them off a map or measure with GPS).
* `distance` is the real walking distance. If omitted, the straight-line distance is used.
* The loader **rejects** duplicate ids/names, paths to undefined nodes, and any
  `distance` shorter than the straight line between its ends (physically impossible,
  and it would break the heuristic).

Use another file with `python main.py --map my_campus.json list`.

## Project structure

```text
Campus-Navigation-Hill-Climbing/
├── main.py                    # entry point
├── campus_map.json            # campus graph (nodes, edges, coordinates)
├── campus_navigator/
│   ├── graph.py               # graph model, JSON loading, validation
│   ├── heuristic.py           # straight-line distance heuristic
│   ├── hill_climbing.py       # the Hill Climbing search
│   ├── baselines.py           # A* and Dijkstra for comparison
│   ├── analysis.py            # all-pairs evaluation
│   ├── visualize.py           # optional matplotlib map drawing
│   └── cli.py                 # command-line interface
├── tests/test_routes.py       # 27 unit tests (TC-01 to TC-08 from the report + more)
├── docs/                      # images, test results, project report
├── .github/workflows/ci.yml   # runs the tests on every push
├── requirements.txt           # optional: matplotlib
└── LICENSE
```

The modules map onto the Chapter 5 design: map module (`graph.py`), input validation
(`graph.resolve`), heuristic module, Hill Climbing module and output module (`cli.py`).

## Testing

```bash
python -m unittest discover -s tests -v
```

Tests `test_tc01` to `test_tc08` implement the eight test cases proposed in Chapter 6 of the
report. Additional tests check that A\* equals Dijkstra on every pair, that Hill Climbing
never beats the shortest path, that returned routes only use real edges, map validation, and CLI exit
codes. Recorded results: [`docs/test_results.md`](docs/test_results.md).

## Limitations

* Hill Climbing can fail even when a route exists, and a route it finds may not be the shortest.
  The program reports this clearly instead of presenting results as optimal.
* The bundled map is a small illustrative example, not a surveyed campus.
* Straight-line distance ignores buildings and fences, which is what creates local optima.

## Future scope

* Random-restart or simulated-annealing variants to escape local optima.
* Clickable map interface, GPS or QR-code start location, blocked-path updates.
* Accessibility-aware routing (step-free paths) and walking-time estimates.

## Team

| Name | University Roll Number |
| --- | --- |
| Nabaparna Mondal | 27600124143 |
| Md Taufique Anwar Ansari | 27600124144 |
| Jayed Islam | 27600124145 |
| Adnan Sadique | 27600124146 |
| Ahammed Sohan Reja | 27600124147 |

## References

1. S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed., Pearson, 2021.
2. Python Software Foundation, [Python 3 documentation](https://docs.python.org/3/).

## License

Released under the [MIT License](LICENSE).
