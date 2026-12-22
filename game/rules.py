"""The rules of XO in one place: which cells form a line, on any board size.

A board is stored as two integers, one per player. Bit number `c` is 1 when
that player owns cell `c`. Cells are numbered row by row from the top left.
"""

from functools import lru_cache

X = "X"
O = "O"
SIZES = (4, 5)


def other(player: str) -> str:
    return O if player == X else X


@lru_cache(maxsize=None)
def winning_lines(size: int) -> tuple[tuple[int, ...], ...]:
    """Every full row, column and diagonal. Built once per size, then reused."""
    n = range(size)
    rows = [tuple(r * size + c for c in n) for r in n]
    columns = [tuple(r * size + c for r in n) for c in n]
    diagonals = [
        tuple(i * size + i for i in n),
        tuple(i * size + (size - 1 - i) for i in n),
    ]
    return tuple(rows + columns + diagonals)


@lru_cache(maxsize=None)
def line_masks(size: int) -> tuple[int, ...]:
    """The same lines as bit masks, so a win check is a single `&`."""
    return tuple(sum(1 << cell for cell in line) for line in winning_lines(size))


@lru_cache(maxsize=None)
def masks_through(size: int) -> tuple[tuple[int, ...], ...]:
    """For each cell, only the lines that pass through it."""
    return tuple(
        tuple(mask for mask in line_masks(size) if mask >> cell & 1)
        for cell in range(size * size)
    )
