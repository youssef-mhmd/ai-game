"""Every tunable number in the project."""

# --- Evaluation -----------------------------------------------------------
# Value of a line holding 0, 1, 2, 3 or 4 of one player's marks and none of
# the other's. A line with both marks is dead and worth nothing.
LINE_VALUES = (0, 1, 10, 100, 1000)
CENTRE_BONUS = 3
TEMPO_BONUS = 2
WIN_SCORE = 1_000_000

# --- AI levels ------------------------------------------------------------
# depth: how many moves ahead, per board size (16 on 4x4 = to the end).
# mistakes: how often the AI plays a random move, like a person not paying attention.
# seconds: time budget per move. None = always finish the full depth.
LEVELS = {
    "easy": {"depth": {4: 1, 5: 1}, "seconds": {4: None, 5: None}, "mistakes": 0.4},
    "medium": {"depth": {4: 3, 5: 3}, "seconds": {4: None, 5: None}, "mistakes": 0.15},
    "hard": {"depth": {4: 16, 5: 9}, "seconds": {4: None, 5: 2.0}, "mistakes": 0.0},
}

# When several moves have the same best score, a search this shallow picks the
# most aggressive of them.
TIE_BREAK_DEPTH = 1
