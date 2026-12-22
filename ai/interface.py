"""The one door between the game and any AI: choose_move(state) -> cell."""

import random
from typing import Protocol

from ai.minimax import MinimaxAI
from config import LEVELS
from game.board import GameState


class Player(Protocol):
    def choose_move(self, state: GameState) -> int: ...


class RandomAI:
    """Baseline: any legal move. A real AI must beat this clearly."""

    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)

    def choose_move(self, state: GameState) -> int:
        return self.rng.choice(state.legal_moves())


def make_ai(level: str, size: int, seed: int | None = None) -> Player:
    if level == "random":
        return RandomAI(seed)
    settings = LEVELS[level]
    return MinimaxAI(
        settings["depth"][size], settings["seconds"][size], seed, mistakes=settings["mistakes"]
    )
