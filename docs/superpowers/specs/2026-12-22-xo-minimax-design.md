# XO (4x4 / 5x5) with Minimax: design

Status: approved in conversation, 2026-12-22. Changed the same day at the user's request: web
interface only, no pygame and no FastAPI. The Python runs in the browser through Pyodide so the
site can be hosted on GitHub Pages. Where the text below disagrees, this note wins.

## Intent
Course project, Track 1, proposal 2.1 (`docs/ai_project.pdf`). Aim for the best grade while
staying simple enough for the student to explain line by line.

## Goals
- Complete game: 4x4 and 5x5 with the same code, legal-move checks, win/draw, score, restart, move counter.
- AI behind `choose_move(state)`: random baseline plus three minimax levels.
- Modes: human vs AI, human vs human, AI vs AI (spectator).
- Extensions: iterative deepening under a time budget, transposition table, panel scoring every move considered.
- Extras: score heat-map, live search stats, hint, undo, replay.
- Evidence: win rate vs random, level vs level, depth vs time, pruning/ordering ablation, with charts.
- Tests and README.

## Non-goals
Accounts, online multiplayer, deployment, databases, Track 2.

## Constraints
- Python via uv, pinned to 3.12 (pygame wheels). Next.js for the web interface.
- No AI logic in `game/`; no rendering in `ai/`.
- The guide requires pygame, so a pygame interface covers every required deliverable.

## Approaches
1. **Next.js + pygame over one Python core (chosen).** More code, meets the guide, shows the separation.
2. Next.js only. Less code, risks failing the pygame requirement.
3. Port the AI to TypeScript. No server, but duplicates the AI and leaves the Python requirement unmet.

## Decisions left to the builder, and made
- FastAPI is stateless: the client sends board size and move list; Python replays and validates them.
- Evaluation scores lines that are still open, because completed lines only exist in finished games.
