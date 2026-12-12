import os, sys
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from levels import pivots, trend                                             # noqa: E402
from signals import find_break, three_bar, rejection, confirmation, limit_fill   # noqa: E402
from execution import simulate                                              # noqa: E402


def test_pivots_need_k_each_side():
    h = [1, 2, 5, 2, 1, 3, 1]; l = [0.5, 1, 4, 1, 0.2, 2, 0.5]
    ph, pl = pivots(h, l, 2)
    assert list(ph) == [2] and list(pl) == [4]


def test_trend_up_down_neutral():
    up_h = [1, 3, 2, 2.5, 4, 3, 3.5, 5, 4, 4.2]; up_l = [x - 1 for x in up_h]
    assert trend(up_h, up_l, 1) == "up"
    assert trend([-x for x in up_l], [-x for x in up_h], 1) == "down"
    assert trend([1, 1, 1, 1, 1], [0, 0, 0, 0, 0], 1) == "neutral"


def test_break_needs_close_beyond():
    c = np.array([9.9, 10.0, 10.05, 10.2]); assert find_break(c, 10.0, 0, 4, 9.8) == 2


def test_three_bar_valid_and_very_bullish():
    # break at 0, bar1 dips to level, bar2 dips & closes above, bar3 closes above bar2 high and bar1 high
    o = np.array([9.9, 10.3, 10.05, 10.1]); h = np.array([10.4, 10.35, 10.15, 10.5])
    l = np.array([9.9, 10.02, 9.99, 10.08]); c = np.array([10.3, 10.05, 10.1, 10.45])
    p = three_bar(o, h, l, c, 10.0, 0.05, 0, 4, l.copy())
    assert p == dict(j1=1, j2=2, j3=3, very=True)


def test_three_bar_invalid_when_bar3_closes_below_level():
    o = np.array([9.9, 10.3, 10.05, 10.1]); h = np.array([10.4, 10.35, 10.15, 10.12])
    l = np.array([9.9, 10.02, 9.99, 9.9]); c = np.array([10.3, 10.05, 10.1, 9.95])
    assert three_bar(o, h, l, c, 10.0, 0.05, 0, 4, l.copy()) is None


def test_rejection_confirmation_limit():
    o = np.array([9.9, 10.2, 10.1, 10.12]); h = np.array([10.3, 10.25, 10.15, 10.3])
    l = np.array([9.9, 10.1, 9.96, 10.1]); c = np.array([10.2, 10.15, 10.12, 10.28])
    r = rejection(o, h, l, c, 10.0, 0.05, 0, 4)
    assert r == 2 and confirmation(h, c, r, 4) == 3
    assert limit_fill(l, 10.0, 0, 4) == 2          # low 9.96 < 10.0 trades through


def test_stop_first_on_ambiguous_bar_and_lock():
    o = np.array([10, 10, 10]); h = np.array([10, 11, 11]); l = np.array([10, 9, 9]); c = np.array([10, 10, 10])
    day = np.zeros(3, int); lock = np.zeros(3, bool)
    px, j, why, _ = simulate(o, h, l, c, day, lock, 0, 10.0, 9.5, 10.8, False, 1)
    assert why == "STOP" and px == 9.5
    lock[1] = True
    px, j, why, locks = simulate(o, h, l, c, day, lock, 0, 10.0, 9.5, None, False, 1)
    assert locks == 1 and j == 2


def test_two_bar_does_not_need_bar3():
    from signals import two_bar
    h = np.array([10.4, 10.35, 10.15]); l = np.array([9.9, 10.02, 9.99]); c = np.array([10.3, 10.05, 10.1])
    assert two_bar(h, l, c, 10.0, 0.05, 0, 3) == (1, 2)
