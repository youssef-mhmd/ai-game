import json

import pytest

from bridge import call

WON = [0, 4, 1, 5, 2, 6, 3]


def ask(name, **request):
    return json.loads(call(name, json.dumps(request)))


def test_state_reports_the_winning_line():
    body = ask("state", size=4, moves=WON)
    assert body["winner"] == "X" and body["winning_line"] == [0, 1, 2, 3] and body["is_over"]


def test_move_returns_the_reasons():
    body = ask("move", size=4, moves=[5], level="hard")
    assert body["state"]["moves"] == [5, body["move"]]
    assert len(body["analysis"]["scores"]) == 15 and body["analysis"]["verdict"] == "Draw"


def test_random_has_no_reasons():
    assert ask("move", size=5, moves=[], level="random")["analysis"] is None


@pytest.mark.parametrize(
    "name, request_",
    [
        ("state", {"size": 4, "moves": [0, 0]}),
        ("state", {"size": 4, "moves": [16]}),
        ("state", {"size": 3, "moves": []}),
        ("state", {"size": 4, "moves": WON + [10]}),
        ("move", {"size": 4, "moves": WON, "level": "easy"}),
        ("move", {"size": 4, "moves": [], "level": "expert"}),
    ],
)
def test_bad_requests_are_refused(name, request_):
    with pytest.raises((ValueError, KeyError)):
        ask(name, **request_)
