"""Board state: making moves, undoing them, and detecting the end of the game."""

from game.rules import O, SIZES, X, line_masks, masks_through, winning_lines


class IllegalMove(ValueError):
    pass


class GameState:
    """One game of XO. X always moves first."""

    def __init__(self, size: int = 4):
        if size not in SIZES:
            raise ValueError(f"Board size must be one of {SIZES}")
        self.size = size
        self.x = 0  # bit mask of X's cells
        self.o = 0  # bit mask of O's cells
        self.moves: list[int] = []
        self.winner: str | None = None

    @classmethod
    def from_moves(cls, size: int, moves: list[int]) -> "GameState":
        """Rebuild a game from its move list, checking every move."""
        state = cls(size)
        for move in moves:
            state.play(move)
        return state

    def copy(self) -> "GameState":
        return GameState.from_moves(self.size, self.moves)

    @property
    def to_move(self) -> str:
        return O if len(self.moves) % 2 else X

    @property
    def is_full(self) -> bool:
        return len(self.moves) == self.size * self.size

    @property
    def is_over(self) -> bool:
        return self.winner is not None or self.is_full

    def cell(self, index: int) -> str | None:
        if self.x >> index & 1:
            return X
        if self.o >> index & 1:
            return O
        return None

    def legal_moves(self) -> list[int]:
        if self.is_over:
            return []
        taken = self.x | self.o
        return [c for c in range(self.size * self.size) if not taken >> c & 1]

    def play(self, cell: int) -> None:
        if self.is_over:
            raise IllegalMove("The game is already over")
        if not 0 <= cell < self.size * self.size:
            raise IllegalMove(f"Cell {cell} is outside the board")
        bit = 1 << cell
        if (self.x | self.o) & bit:
            raise IllegalMove(f"Cell {cell} is already taken")

        player = self.to_move
        if player == X:
            self.x |= bit
            mine = self.x
        else:
            self.o |= bit
            mine = self.o
        self.moves.append(cell)

        # Only a line through the new mark can have just been completed.
        for mask in masks_through(self.size)[cell]:
            if mine & mask == mask:
                self.winner = player
                break

    def undo(self) -> int:
        """Take back the last move and return the cell it was on."""
        if not self.moves:
            raise IllegalMove("There is nothing to undo")
        cell = self.moves.pop()
        keep = ~(1 << cell)
        self.x &= keep
        self.o &= keep
        self.winner = None  # play stops at a win, so the earlier position has none
        return cell

    def winning_line(self) -> tuple[int, ...] | None:
        if self.winner is None:
            return None
        mine = self.x if self.winner == X else self.o
        for cells, mask in zip(winning_lines(self.size), line_masks(self.size)):
            if mine & mask == mask:
                return cells
        return None
