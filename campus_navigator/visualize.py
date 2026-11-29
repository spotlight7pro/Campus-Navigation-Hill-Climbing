"""Optional map drawing (requires matplotlib: ``pip install matplotlib``)."""

from __future__ import annotations

from typing import Optional, Sequence

from .graph import CampusGraph


def plot_campus(
    graph: CampusGraph,
    output: str,
    hill_path: Optional[Sequence[str]] = None,
    best_path: Optional[Sequence[str]] = None,
    title: str = "Campus map",
) -> None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise RuntimeError("Plotting needs matplotlib: pip install matplotlib") from exc

    fig, ax = plt.subplots(figsize=(9, 6.5))
    for a, b, dist in graph.edges:
        la, lb = graph.location(a), graph.location(b)
        ax.plot([la.x, lb.x], [la.y, lb.y], color="#b0b7c3", linewidth=1.5, zorder=1)
        ax.text((la.x + lb.x) / 2, (la.y + lb.y) / 2, f"{dist:g}", fontsize=7,
                color="#6b7280", ha="center", va="center",
                bbox=dict(facecolor="white", edgecolor="none", pad=0.8), zorder=2)

    def draw(path, color, width, style, label, offset):
        if not path or len(path) < 2:
            return
        xs = [graph.location(n).x + offset for n in path]
        ys = [graph.location(n).y + offset for n in path]
        ax.plot(xs, ys, color=color, linewidth=width, linestyle=style, label=label,
                zorder=3, solid_capstyle="round")

    draw(best_path, "#16a34a", 4, "-", "A* (shortest)", 0)
    draw(hill_path, "#dc2626", 2.5, "--", "Hill Climbing", 0)

    for loc in graph.locations:
        ax.scatter(loc.x, loc.y, s=140, color="#1d4ed8", zorder=4,
                   edgecolor="white", linewidth=1.5)
        ax.annotate(loc.name, (loc.x, loc.y), textcoords="offset points", xytext=(0, 11),
                    ha="center", fontsize=9, fontweight="bold", zorder=5)

    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.set_xlabel("metres (east)")
    ax.set_ylabel("metres (north)")
    ax.set_aspect("equal", adjustable="datalim")
    ax.margins(0.12)
    ax.grid(alpha=0.2)
    if hill_path or best_path:
        ax.legend(loc="best")
    fig.tight_layout()
    fig.savefig(output, dpi=160)
    plt.close(fig)
