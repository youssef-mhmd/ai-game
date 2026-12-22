"""Minimax with alpha-beta pruning.

X tries to make the score as large as possible, O as small as possible.
On top of that: move ordering, a transposition table (memory of positions
already searched) and iterative deepening (depth 1, 2, 3... until time is up).
"""

import random
import time
from dataclasses import dataclass
from functools import lru_cache

from ai.evaluation import evaluate, is_dead_draw
from config import TIE_BREAK_DEPTH, WIN_SCORE
from game.board import GameState
from game.rules import X, line_masks

INFINITY = 10 * WIN_SCORE
EXACT, AT_LEAST, AT_MOST = range(3)


class OutOfTime(Exception):
    pass


@dataclass
class SearchResult:
    move: int
    score: int  # from the point of view of the player who is moving
    scores: dict[int, int]  # every move considered -> its score, same point of view
    depth: int = 0
    nodes: int = 0
    cutoffs: int = 0
    table_hits: int = 0
    seconds: float = 0.0
    solved: bool = False  # the search reached the end of every line of play


@lru_cache(maxsize=None)
def centre_first(size: int) -> tuple[int, ...]:
    """Centre, then corners, then edges, then the rest."""
    last = size - 1
    middle = {size // 2, last - size // 2}

    def rank(cell: int) -> int:
        r, c = divmod(cell, size)
        if r in middle and c in middle:
            return 0
        if r in (0, last) and c in (0, last):
            return 1
        return 2 if r in (0, last) or c in (0, last) else 3

    return tuple(sorted(range(size * size), key=rank))


class MinimaxAI:
    def __init__(
        self,
        depth: int,
        seconds: float | None = None,
        seed: int | None = None,
        mistakes: float = 0.0,
        pruning: bool = True,
        ordering: bool = True,
        table: bool = True,
        threats: bool = True,
        exact_scores: bool = True,
    ):
        """The last five switches exist so experiments can turn a technique off.

        exact_scores searches every first move with a full window. That costs
        time, but gives the true score of each move instead of only a bound.
        """
        self.depth = depth
        self.seconds = seconds
        self.rng = random.Random(seed)
        self.mistakes = mistakes
        self.pruning = pruning
        self.ordering = ordering
        self.use_table = table
        self.threats = threats
        self.exact_scores = exact_scores

    def choose_move(self, state: GameState) -> int:
        return self.analyse(state).move

    def analyse(self, state: GameState) -> SearchResult:
        """Search and return the move together with the reasons for it."""
        if state.is_over:
            raise ValueError("The game is over, there is no move to choose")
        state = state.copy()  # never touch the caller's game
        started = time.perf_counter()
        self.nodes = self.cutoffs = self.table_hits = 0
        self.table: dict = {}
        self.deadline = None

        remaining = state.size**2 - len(state.moves)
        max_depth = min(self.depth, remaining)
        # Without a time budget there is no need to work up to the full depth.
        depths = [max_depth] if self.seconds is None else range(1, max_depth + 1)

        scores: dict[int, int] = {}
        reached = 0
        for depth in depths:
            try:
                scores = self._score_moves(state.copy(), depth, scores)
            except OutOfTime:
                break  # keep the last depth that finished
            reached = depth
            if self.seconds is not None:
                self.deadline = started + self.seconds
            if max(scores.values()) > WIN_SCORE // 2:
                break  # a forced win is found, deeper search cannot change it

        best = max(scores.values())
        if self.rng.random() < self.mistakes:
            move = self.rng.choice(list(scores))
        else:
            move = self._pick(state, scores, reached)
        return SearchResult(
            move=move,
            score=scores[move],
            scores=scores,
            depth=reached,
            nodes=self.nodes,
            cutoffs=self.cutoffs,
            table_hits=self.table_hits,
            seconds=time.perf_counter() - started,
            solved=reached == remaining or abs(best) > WIN_SCORE // 2,
        )

    def _pick(self, state: GameState, scores: dict[int, int], reached: int) -> int:
        """Choose among the moves that are as good as the best.

        Minimax assumes a perfect opponent, so it often says "all of these are
        a draw" and would pick any of them. Real opponents slip, so among those
        moves we want the one that builds the most threats right now.
        """
        best = max(scores.values())
        good = [m for m, s in scores.items() if s == best]
        if len(good) > 1 and reached > TIE_BREAK_DEPTH:
            self.table, self.deadline = {}, None
            shallow = self._score_moves(state.copy(), TIE_BREAK_DEPTH, {})
            most = max(shallow[m] for m in good)
            good = [m for m in good if shallow[m] == most]
        return self.rng.choice(good)

    def _score_moves(self, state: GameState, depth: int, previous: dict) -> dict[int, int]:
        """Score each legal move for the player to move."""
        maximising = state.to_move == X
        sign = 1 if maximising else -1
        moves = self._ordered(state)
        if previous:  # best move of the previous depth first
            moves.sort(key=lambda m: -previous[m])

        alpha, beta = -INFINITY, INFINITY
        scores = {}
        for move in moves:
            state.play(move)
            score = self._search(state, depth - 1, alpha, beta)
            state.undo()
            scores[move] = sign * score
            if not self.exact_scores and self.pruning:
                # The 1 keeps later moves that only tie from looking equal
                # to the best when they are really just "no better than".
                if maximising:
                    alpha = max(alpha, score - 1)
                else:
                    beta = min(beta, score + 1)
        return scores

    def _search(self, state: GameState, depth: int, alpha: int, beta: int) -> int:
        """Minimax value of the position. Positive is good for X."""
        self.nodes += 1
        if self.deadline and self.nodes % 512 == 0 and time.perf_counter() > self.deadline:
            raise OutOfTime

        if state.winner:
            # Fewer marks on the board = a faster win = a better score.
            value = WIN_SCORE - len(state.moves)
            return value if state.winner == X else -value
        if state.is_full or is_dead_draw(state):
            return 0
        if depth == 0:
            return evaluate(state)

        # Have we searched this position before, at least this deep?
        key = (state.x, state.o)
        remembered = self.table.get(key) if self.use_table else None
        first = None
        if remembered:
            old_depth, value, kind, first = remembered
            if old_depth >= depth and (
                kind == EXACT
                or (kind == AT_LEAST and value >= beta)
                or (kind == AT_MOST and value <= alpha)
            ):
                self.table_hits += 1
                return value

        moves = self._forced(state) if self.threats else None
        if moves is None:
            moves = self._ordered(state)
        if first in moves:
            moves.remove(first)
            moves.insert(0, first)

        original_alpha, original_beta = alpha, beta
        maximising = state.to_move == X
        best = -INFINITY if maximising else INFINITY
        best_move = moves[0]
        for move in moves:
            state.play(move)
            value = self._search(state, depth - 1, alpha, beta)
            state.undo()
            if maximising:
                if value > best:
                    best, best_move = value, move
                alpha = max(alpha, best)
            else:
                if value < best:
                    best, best_move = value, move
                beta = min(beta, best)
            if self.pruning and alpha >= beta:
                # The opponent already has a better option earlier in the
                # tree and will never let the game come here.
                self.cutoffs += 1
                break

        if self.use_table:
            if best <= original_alpha:
                kind = AT_MOST
            elif best >= original_beta:
                kind = AT_LEAST
            else:
                kind = EXACT
            self.table[key] = (depth, best, kind, best_move)
        return best

    def _forced(self, state: GameState) -> list[int] | None:
        """The only move worth searching, when a line is one mark from complete.

        If we can win now, every other move is pointless. If the opponent could
        win next turn, every move except the block loses. Otherwise None.
        """
        mine, theirs = state.x, state.o
        if state.to_move != X:
            mine, theirs = theirs, mine
        block = None
        for mask in line_masks(state.size):
            if not theirs & mask:
                gap = mask & ~mine
                if gap.bit_count() == 1:
                    return [gap.bit_length() - 1]
            elif not mine & mask:
                gap = mask & ~theirs
                if gap.bit_count() == 1:
                    block = gap.bit_length() - 1
        return None if block is None else [block]

    def _ordered(self, state: GameState) -> list[int]:
        if not self.ordering:
            return state.legal_moves()
        taken = state.x | state.o
        return [c for c in centre_first(state.size) if not taken >> c & 1]


def describe_score(score: int, marks: int, solved: bool) -> str:
    """Turn a score into words, given how many marks were on the board."""
    if abs(score) > WIN_SCORE // 2:
        distance = WIN_SCORE - abs(score) - marks
        return f"{'Win' if score > 0 else 'Loss'} in {distance}"
    if solved and score == 0:
        return "Draw"
    return f"{score:+d}" if score else "0"
