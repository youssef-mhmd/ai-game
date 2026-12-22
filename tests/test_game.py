import pytest

from game.board import GameState, IllegalMove
from game.rules import winning_lines


@pytest.mark.parametrize("size", [4, 5])
def test_every_line_wins_for_both_players(size):
    lines = winning_lines(size)
    assert len(lines) == 2 * size + 2
    for line in lines:
        spare = [c for c in range(size * size) if c not in line]
        x_first = [m for pair in zip(line, spare) for m in pair][:-1]
        state = GameState.from_moves(size, x_first)
        assert state.winner == "X" and state.winning_line() == line

        # O completes the line; X's extra cells must not form a line themselves.
        for shift in range(len(spare)):
            xs = (spare[shift:] + spare[:shift])[:size]
            if not any(set(l) <= set(xs) for l in lines):
                break
        state = GameState.from_moves(size, [m for pair in zip(xs, line) for m in pair])
        assert state.winner == "O"


def test_full_board_without_a_line_is_a_draw():
    x = [0, 1, 6, 7, 8, 9, 14, 15]
    o = [2, 3, 4, 5, 10, 11, 12, 13]
    state = GameState.from_moves(4, [m for pair in zip(x, o) for m in pair])
    assert state.is_over and state.winner is None and state.legal_moves() == []


@pytest.mark.parametrize("move", [-1, 16, 5])
def test_illegal_moves_are_refused(move):
    state = GameState.from_moves(4, [5])
    with pytest.raises(IllegalMove):
        state.play(move)
    assert state.moves == [5]


def test_no_moves_after_a_win_and_undo_reopens_the_game():
    state = GameState.from_moves(4, [0, 4, 1, 5, 2, 6, 3])
    with pytest.raises(IllegalMove):
        state.play(10)
    assert state.undo() == 3
    assert state.winner is None and state.to_move == "X" and state.cell(3) is None


def test_undo_on_an_empty_board_is_refused():
    with pytest.raises(IllegalMove):
        GameState(4).undo()


def test_other_sizes_are_refused():
    with pytest.raises(ValueError):
        GameState(3)
