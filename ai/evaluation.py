"""Heuristic score of an unfinished position. Positive is good for X.

The project guide suggests counting *completed* lines, but a completed line
ends the game, so that count is always zero here. We score the lines that can
still be completed instead: the more marks on an open line, the more it is worth.
"""

from functools import lru_cache

from config import CENTRE_BONUS, LINE_VALUES, TEMPO_BONUS
from game.board import GameState
from game.rules import X, line_masks


@lru_cache(maxsize=None)
def centre_mask(size: int) -> int:
    """The middle cell on 5x5, the middle four on 4x4."""
    middle = [size // 2] if size % 2 else [size // 2 - 1, size // 2]
    return sum(1 << (r * size + c) for r in middle for c in middle)


def evaluate(state: GameState) -> int:
    x, o = state.x, state.o
    score = 0
    for mask in line_masks(state.size):
        in_x, in_o = x & mask, o & mask
        if in_x and not in_o:
            score += LINE_VALUES[in_x.bit_count()]
        elif in_o and not in_x:
            score -= LINE_VALUES[in_o.bit_count()]

    centre = centre_mask(state.size)
    score += CENTRE_BONUS * ((x & centre).bit_count() - (o & centre).bit_count())
    score += TEMPO_BONUS if state.to_move == X else -TEMPO_BONUS
    return score


def is_dead_draw(state: GameState) -> bool:
    """True when every line holds both marks, so nobody can win any more."""
    x, o = state.x, state.o
    return all(x & mask and o & mask for mask in line_masks(state.size))
