from dronecount.crossing import Crossing
from dronecount.matching import match


def at(frame, along=50, direction=1, clear=None):
    return Crossing(frame, along, direction, 0, frame if clear is None else clear)


def test_time_place_and_direction_must_agree():
    truth = [at(100)]
    assert match(truth, [at(160)], fps=30)[0] == [(0, 0)]
    assert match(truth, [at(200)], fps=30) == ([], [0], [0])
    assert match(truth, [at(100, along=120)], fps=30)[0] == []
    assert match(truth, [at(100, direction=-1)], fps=30)[0] == []


def test_one_partner_each():
    pairs, missed, extra = match([at(100)], [at(100), at(103)], fps=30)
    assert (pairs, missed, extra) == ([(0, 0)], [], [1])


def test_as_many_pairs_as_possible():
    # The first car could take either partner. Taking the nearest one would leave the second alone.
    pairs, missed, extra = match([at(100), at(40)], [at(90), at(180)], fps=30)
    assert (sorted(pairs), missed, extra) == ([(0, 1), (1, 0)], [], [])


def test_a_long_wait_on_the_line_is_not_a_difference():
    assert match([at(100, clear=900)], [at(880)], fps=30)[0] == [(0, 0)]


def test_empty_lists():
    assert match([], [at(1)], fps=30) == ([], [], [0])
    assert match([at(1)], [], fps=30) == ([], [0], [])
