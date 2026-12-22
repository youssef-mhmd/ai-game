"""Do the levels really get stronger? Plays full games between them.

Run: uv run python -m experiments.matches

Each pairing splits the first move evenly. On 5x5, Hard gets HARD_SECONDS per
move here instead of the 2 seconds it has in the real game, so that hundreds of
games finish quickly. Its results are therefore a cautious estimate.
"""

import os
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ai.interface import make_ai
from experiments.search import RESULTS, save
from game.board import GameState

LEVELS = ("random", "easy", "medium", "hard")
GAMES = 40
HARD_SECONDS = 0.2


def play(job: tuple[int, str, str, int]) -> str:
    size, a, b, seed = job
    players = [make_ai(a, size, seed), make_ai(b, size, seed + 10_000)]
    for name, player in zip((a, b), players):
        if name == "hard" and size == 5:
            player.seconds = HARD_SECONDS
    a_is_x = seed % 2 == 0
    state = GameState(size)
    while not state.is_over:
        x_turn = state.to_move == "X"
        state.play(players[0 if x_turn == a_is_x else 1].choose_move(state))
    if state.winner is None:
        return "draw"
    return "a" if (state.winner == "X") == a_is_x else "b"


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    pairs = [(s, b, a) for s in (4, 5) for a, b in combinations(LEVELS, 2)]  # stronger first
    jobs = [(*pair, seed) for pair in pairs for seed in range(GAMES)]
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        outcomes = list(pool.map(play, jobs))
    rows = []
    for i, (size, a, b) in enumerate(pairs):
        part = outcomes[i * GAMES : (i + 1) * GAMES]
        rows.append({
            "board": f"{size}x{size}", "stronger": a, "weaker": b, "games": GAMES,
            "wins": part.count("a"), "draws": part.count("draw"), "losses": part.count("b"),
        })
    save("matches", rows)

    figure, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained", sharey=True)
    for axis, board in zip(axes, ("4x4", "5x5")):
        part = [r for r in rows if r["board"] == board]
        names = [f"{r['stronger']} vs {r['weaker']}" for r in part]
        left = [0] * len(part)
        for key, colour in (("wins", "#1f5fa8"), ("draws", "#c9ced6"), ("losses", "#c8553d")):
            values = [100 * r[key] / r["games"] for r in part]
            axis.barh(names, values, left=left, color=colour, label=key)
            left = [l + v for l, v in zip(left, values)]
        axis.set(title=board, xlabel=f"% of {GAMES} games, for the first-named AI", xlim=(0, 100))
        axis.spines[["top", "right"]].set_visible(False)
    axes[0].invert_yaxis()
    figure.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=3, frameon=False)
    figure.savefig(RESULTS / "matches.png", dpi=150)


if __name__ == "__main__":
    main()
