# XO Minimax Implementation Plan

**Goal:** XO on 4x4/5x5 with an alpha-beta AI, playable in pygame and in Next.js.
**Architecture:** `game/` holds rules, `ai/` holds search, `main.py` + `game/render.py` are pygame, `server/` exposes the same core to `web/`.
**Tech Stack:** Python 3.12, uv, pygame, FastAPI, matplotlib, pytest, Next.js.
**Spec:** docs/superpowers/specs/2026-12-22-xo-minimax-design.md

## Global Constraints
- `game/` never imports `ai/`; `ai/` never imports pygame.
- Every AI implements `choose_move(state) -> int`. Tunables live in `config.py`.

## Review Focus
- Illegal, repeated or post-game moves sent to the server: 422, never a crash.
- Move requested when the game is over: 422.
- New game or undo while the AI is thinking: the stale reply is ignored.
- Time budget expiring mid-search: last completed depth's move is used and the state is restored.
- Server not running: the web page says so and offers a retry.

## Tasks
- [x] 1. Engine: `GameState(size)`, `play`, `undo`, `legal_moves`, `winner`, `winning_line`, `is_over`. Tests: every line wins, draw, illegal moves, undo.
- [x] 2. AI: `evaluate(state)`, `MinimaxAI`, `RandomAI`, `make_ai(level)`. Tests: takes wins, blocks, equals plain minimax, state unchanged, time budget.
- [x] 3. Experiments: CSV and PNG in `results/`.
- [x] 4. pygame interface.
- [x] 5. FastAPI server with tests.
- [x] 6. Next.js interface, checked in a real browser.
- [x] 7. README with measured numbers only.
