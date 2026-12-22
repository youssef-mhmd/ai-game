"""The door between the web page and the Python game.

The page runs this file inside the browser with Pyodide. It keeps no game of its
own: every call carries the board size and the list of moves, and the engine
replays them, so an illegal game can never get through.
"""

import json

from ai.interface import make_ai
from ai.minimax import describe_score
from game.board import GameState


def describe(state: GameState) -> dict:
    return {
        "size": state.size,
        "moves": state.moves,
        "cells": [state.cell(c) for c in range(state.size**2)],
        "to_move": state.to_move,
        "winner": state.winner,
        "winning_line": state.winning_line(),
        "is_over": state.is_over,
    }


def get_state(size: int, moves: list[int]) -> dict:
    return describe(GameState.from_moves(size, moves))


def get_move(size: int, moves: list[int], level: str) -> dict:
    """Ask an AI for its move, and why. Also used for hints."""
    state = GameState.from_moves(size, moves)
    if state.is_over:
        raise ValueError("The game is already over")
    player = make_ai(level, size)
    analysis = None
    if level == "random":
        move = player.choose_move(state)
    else:
        result = player.analyse(state)
        move = result.move
        labels = {
            cell: describe_score(score, len(state.moves), result.solved)
            for cell, score in result.scores.items()
        }
        analysis = {
            "verdict": labels[move],
            "scores": result.scores,
            "labels": labels,
            "depth": result.depth,
            "nodes": result.nodes,
            "cutoffs": result.cutoffs,
            "table_hits": result.table_hits,
            "seconds": result.seconds,
            "solved": result.solved,
        }
    state.play(move)
    return {"move": move, "analysis": analysis, "state": describe(state)}


def call(name: str, request: str) -> str:
    """JSON in, JSON out: the only function the page calls."""
    action = {"state": get_state, "move": get_move}[name]
    return json.dumps(action(**json.loads(request)))
