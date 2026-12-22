# XO (4×4 and 5×5) with a Minimax AI

Track 1, proposal 2.1. The game and AI are Python. The interface is a Next.js page
that runs that Python inside the browser with [Pyodide](https://pyodide.org), so there is no server.

![Web interface](docs/images/web.png)

## Run it

You need [Node.js](https://nodejs.org).

```
cd web
npm install
npm run dev
```

Then open http://localhost:3000. After changing a Python file, restart `npm run dev`.

**Tests and experiments** (need [uv](https://docs.astral.sh/uv/))

```
uv run pytest
uv run python -m experiments.search
uv run python -m experiments.matches
```

## Put it on GitHub Pages

1. Create an empty repository on GitHub.
2. In its **Settings, Pages**, set **Source** to **GitHub Actions**.
3. From this folder, push the project:

```
git init -b main
git add .
git commit -m "XO with a minimax AI"
git remote add origin https://github.com/USERNAME/REPOSITORY.git
git push -u origin main
```

Every push to `main` runs the tests and then publishes to `https://USERNAME.github.io/REPOSITORY/`.

## Rules

X moves first. Players take turns marking an empty cell. The first to fill a whole row,
column or main diagonal wins: 4 in a line on 4×4, 5 on 5×5. A full board with no line is a draw.

## Features

Required by the guide:

- Mouse-driven board, board-size selector, restart, move counter
- Three AI levels, plus a random baseline
- Spectator mode: set both sides to an AI
- The same code for both board sizes

Extensions and extras:

- Iterative deepening under a time budget (Hard on 5×5)
- Memory of evaluated positions
- The score of every reply the AI considered, on the board and as a list
- Search statistics, hint, undo and a running score
- Replay of any earlier move, with the AI's reasoning at that moment

## How it is organised

```
game/         rules and board state. Never imports ai/
ai/           choose_move(state), minimax, evaluation. No drawing code
bridge.py     the one door between the page and Python: JSON in, JSON out
web/          Next.js interface. Holds no rules: Python checks every move
experiments/  produce everything in results/
config.py     every tunable number
```

`web/scripts/copy-python.mjs` bundles the Python files into the site before each build, and
`web/worker/worker.mjs` runs them in a background thread so the page never freezes.

## How the AI works

X wants the highest score, O the lowest. Minimax tries every move, then every reply, and
assumes both sides always choose their best.

1. **Alpha-beta pruning.** Stops exploring a move once the opponent has a reply that already makes it worse than another option.
2. **Move ordering.** Centre, corners, edges, then the rest.
3. **Position memory (transposition table).** Different move orders reach the same board; it is searched once.
4. **Forced moves.** If a line is one mark from complete, only winning or blocking is worth searching.
5. **Iterative deepening.** Searches depth 1, 2, 3… and keeps the last finished depth when time runs out.
6. **Tie-breaking.** When several moves are proven equal, the one that builds the most threats right now is played.

| Level | 4×4 | 5×5 |
|---|---|---|
| Easy | 1 move ahead, 40% random moves | same |
| Medium | 3 moves ahead, 15% random moves | same |
| Hard | to the end of the game | up to 9 moves ahead, within about 2 seconds |

Hard proves that **4×4 is a draw** with perfect play, from the empty board, in about a second.

### A change from the guide: the evaluation function

The guide suggests counting completed lines. A completed line ends the game, so in any
unfinished position that count is always zero. This project scores lines that can **still** be
completed (no opponent mark on them): 1, 10, 100 or 1000 points for 1, 2, 3 or 4 marks. The
centre and side-to-move bonuses follow the guide.

## Evidence

### What each technique saves

Total positions searched over three test positions. Each row adds one technique to those above it.

| Technique | 4×4, depth 5 | 5×5, depth 4 |
|---|---|---|
| Plain minimax | 836,246 | 676,772 |
| + alpha-beta | 52,999 | 33,250 |
| + move ordering | 26,939 | 40,585 |
| + position memory | 16,778 | 35,327 |
| + forced moves | 14,789 | 35,327 |

![Ablation](results/ablation.png)

Alpha-beta removes over 93% of the work on both boards. Centre-first ordering halves the 4×4
search, but in this 5×5 test it was slightly *worse* than plain board order, so the guide's
claim about 5×5 did not hold here. Forced moves cannot help 5×5 at depth 4, because no line is
nearly complete that early.

### Cost of depth

![Depth](results/depth.png)

On 5×5, depth 5 took a median of 0.53 s, depth 6 took 2.6 s and depth 7 took 11 s. That is why
Hard uses a time budget there.

### Do the levels get stronger?

Forty games per pairing, first move split evenly. Results are wins / draws / losses for the first-named AI.

| Pairing | 4×4 | 5×5 |
|---|---|---|
| Easy vs random | 30 / 10 / 0 | 31 / 9 / 0 |
| Medium vs random | 33 / 7 / 0 | 34 / 6 / 0 |
| Hard vs random | 40 / 0 / 0 | 38 / 2 / 0 |
| Medium vs easy | 19 / 19 / 2 | 6 / 31 / 3 |
| Hard vs easy | 21 / 19 / 0 | 5 / 35 / 0 |
| Hard vs medium | 7 / 33 / 0 | 0 / 40 / 0 |

![Matches](results/matches.png)

Wins against Random rise with every level, and Hard lost none of its 240 games. Draws are common
between the stronger levels because one mark is enough to kill a line for good. On 5×5 even
Hard could not beat Medium. Hard had 0.2 s per move on 5×5 here instead of 2 s, to keep the
experiment short.

**What the first version got wrong.** At first Hard beat Random *less* often than Easy did (31
wins against 39 on 4×4), and every game between levels was a draw. Minimax assumes a perfect
opponent, so Hard saw many "equal" draws and did not press for a win, while Easy never slipped. Two
changes fixed it: ties now go to the most aggressive move, and Easy and Medium make random
moves 40% and 15% of the time.

## Limits

- 5×5 is not solved. Hard plays well but its scores there are estimates until late in the game.
- Timings depend on the computer. The counts of positions searched do not, except for Hard on 5×5.
- The tests compare the optimised search with a plain textbook minimax on 12 random late 4×4 positions, and every move's score matches.
