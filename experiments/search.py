"""How much does each technique save, and what does each extra depth cost?

Run: uv run python -m experiments.search
"""

import csv
import statistics
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ai.minimax import MinimaxAI
from game.board import GameState

RESULTS = Path(__file__).parent.parent / "results"
POSITIONS = {4: [[5], [0, 5], [1, 10, 4]], 5: [[12], [0, 12], [6, 12, 8]]}
OFF = dict(pruning=False, ordering=False, table=False, threats=False, exact_scores=False)
STEPS = [
    ("Plain minimax", {}),
    ("+ alpha-beta", {"pruning": True}),
    ("+ move ordering", {"ordering": True}),
    ("+ position memory", {"table": True}),
    ("+ forced moves", {"threats": True}),
]
ABLATION_DEPTH = {4: 5, 5: 4}
MAX_DEPTH = 10
TOO_SLOW = 5.0  # seconds per move: stop going deeper after this


def save(name: str, rows: list[dict]) -> None:
    with open(RESULTS / f"{name}.csv", "w", newline="") as file:
        writer = csv.DictWriter(file, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def ablation(size: int) -> list[dict]:
    rows, switches, expected = [], dict(OFF), None
    for name, change in STEPS:
        switches |= change
        runs = [
            MinimaxAI(ABLATION_DEPTH[size], **switches).analyse(GameState.from_moves(size, p))
            for p in POSITIONS[size]
        ]
        scores = [r.score for r in runs]
        if expected is None:
            expected = scores
        # Forced moves can see one step past the depth limit, so only the
        # techniques before it must reproduce plain minimax exactly.
        if "threats" not in change:
            assert scores == expected, f"{name} changed the answer"
        rows.append({
            "board": f"{size}x{size}",
            "depth": ABLATION_DEPTH[size],
            "technique": name,
            "positions_searched": sum(r.nodes for r in runs),
            "seconds": round(sum(r.seconds for r in runs), 3),
        })
    return rows


def depth_cost(size: int) -> list[dict]:
    rows = []
    for depth in range(1, MAX_DEPTH + 1):
        runs = [
            MinimaxAI(depth, exact_scores=False).analyse(GameState.from_moves(size, p))
            for p in POSITIONS[size]
        ]
        seconds = statistics.median(r.seconds for r in runs)
        rows.append({
            "board": f"{size}x{size}",
            "depth": depth,
            "median_positions": statistics.median(r.nodes for r in runs),
            "median_seconds": round(seconds, 4),
        })
        if seconds > TOO_SLOW:
            break
    return rows


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as pool:  # each board and experiment on its own core
        parts = [pool.submit(work, size) for work in (ablation, depth_cost) for size in (4, 5)]
        ablation_4, ablation_5, depth_4, depth_5 = (part.result() for part in parts)
    rows = ablation_4 + ablation_5
    save("ablation", rows)
    figure, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    for axis, board in zip(axes, ("4x4", "5x5")):
        part = [r for r in rows if r["board"] == board]
        bars = axis.barh([r["technique"] for r in part], [r["positions_searched"] for r in part], color="#1f5fa8")
        axis.bar_label(bars, fmt="{:,.0f}", padding=4)
        axis.set(xscale="log", title=f"{board}, depth {part[0]['depth']}", xlabel="Positions searched (log scale)")
        axis.invert_yaxis()
        axis.margins(x=0.25)
        axis.spines[["top", "right"]].set_visible(False)
    figure.savefig(RESULTS / "ablation.png", dpi=150)

    rows = depth_4 + depth_5
    save("depth", rows)
    figure, axis = plt.subplots(figsize=(7, 4), layout="constrained")
    for board, colour in (("4x4", "#1f5fa8"), ("5x5", "#c8553d")):
        part = [r for r in rows if r["board"] == board]
        axis.plot([r["depth"] for r in part], [r["median_seconds"] for r in part], "o-", color=colour, label=board)
    axis.set(yscale="log", xlabel="Search depth (moves ahead)", ylabel="Seconds per move (log scale)", title="Cost of looking further ahead")
    axis.legend(frameon=False)
    axis.spines[["top", "right"]].set_visible(False)
    figure.savefig(RESULTS / "depth.png", dpi=150)


if __name__ == "__main__":
    main()
