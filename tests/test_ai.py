import random

import pytest

from ai.evaluation import evaluate
from ai.interface import RandomAI, make_ai
from ai.minimax import MinimaxAI
from config import WIN_SCORE
from game.board import GameState


def random_position(size, plies, rng):
    while True:
        state = GameState(size)
        for _ in range(plies):
            if state.is_over:
                break
            state.play(rng.choice(state.legal_moves()))
        if not state.is_over:
            return state


def plain_minimax(state):
    """Textbook minimax to the end of the game: no pruning, no tricks."""
    if state.winner:
        value = WIN_SCORE - len(state.moves)
        return value if state.winner == "X" else -value
    if state.is_full:
        return 0
    values = []
    for move in state.legal_moves():
        state.play(move)
        values.append(plain_minimax(state))
        state.undo()
        # to_move is the parent again after undo
    return max(values) if state.to_move == "X" else min(values)


@pytest.mark.parametrize("seed", range(12))
def test_every_optimisation_keeps_the_exact_minimax_value(seed):
    state = random_position(4, 9 + seed % 2, random.Random(seed))
    sign = 1 if state.to_move == "X" else -1
    truth = {}
    for move in state.legal_moves():
        state.play(move)
        truth[move] = sign * plain_minimax(state)
        state.undo()
    assert MinimaxAI(16).analyse(state).scores == truth
    fast = MinimaxAI(16, exact_scores=False).analyse(state)
    assert fast.score == max(truth.values()) == truth[fast.move]


@pytest.mark.parametrize("depth", [1, 3, 16])
def test_takes_an_immediate_win(depth):
    state = GameState.from_moves(4, [0, 4, 1, 5, 2, 15])
    assert MinimaxAI(depth).choose_move(state) == 3


@pytest.mark.parametrize("depth", [2, 3, 16])
def test_blocks_an_immediate_loss(depth):
    state = GameState.from_moves(4, [0, 4, 1, 5, 2])
    assert MinimaxAI(depth).choose_move(state) == 3


def test_evaluation_is_symmetric_between_players():
    a, b = GameState(5), GameState(5)
    a.x, a.o, a.moves = 0b111, 1 << 12, [0, 12, 1, 24]
    b.x, b.o, b.moves = 1 << 12, 0b111, [0, 12, 1, 24, 2]
    assert evaluate(a) == -evaluate(b)


@pytest.mark.parametrize("level", ["random", "easy", "medium"])
def test_choosing_never_changes_the_game(level):
    state = GameState.from_moves(5, [12, 0, 7])
    move = make_ai(level, 5).choose_move(state)
    assert state.moves == [12, 0, 7] and move in state.legal_moves()


def test_time_budget_is_respected_and_still_gives_a_legal_move():
    state = GameState.from_moves(5, [12])
    result = MinimaxAI(9, seconds=0.2).analyse(state)
    assert result.seconds < 1.0
    assert result.move in state.legal_moves() and set(result.scores) == set(state.legal_moves())
    assert result.depth >= 1 and state.moves == [12]


def test_hard_never_loses_to_random_on_4x4():
    for seed in range(4):
        state = GameState.from_moves(4, [seed])
        hard, rnd = make_ai("hard", 4, seed), RandomAI(seed)
        while not state.is_over:
            state.play((hard if state.to_move == "O" else rnd).choose_move(state))
        assert state.winner != "X"


def test_finished_game_has_no_move():
    with pytest.raises(ValueError):
        make_ai("easy", 4).choose_move(GameState.from_moves(4, [0, 4, 1, 5, 2, 6, 3]))


def test_mistakes_are_random_moves_and_hard_makes_none():
    state = GameState.from_moves(4, [0, 4, 1, 5, 2, 15])  # 3 wins at once
    careless = [MinimaxAI(3, seed=s, mistakes=1.0).choose_move(state) for s in range(30)]
    assert len(set(careless)) > 3 and set(careless) <= set(state.legal_moves())
    assert make_ai("hard", 4).mistakes == 0
