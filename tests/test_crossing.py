import numpy as np
import pytest

from dronecount.crossing import crossings_of_all, distance_to_line, find_crossings

A, B = (0, 0), (100, 0)  # a flat line, 100 pixels long. +1 means downward: y grows


def path(ys, x=50):
    return np.arange(len(ys)), np.c_[np.full(len(ys), x), ys]


def test_distance_has_a_sign():
    assert distance_to_line([[50, 10], [50, -4]], A, B).tolist() == [10, -4]


def test_one_clean_crossing():
    (found,) = find_crossings(*path([-30, -10, 10, 30, 50]), A, B, margin=20)
    assert found.frame == pytest.approx(1.5)
    assert (found.along, found.direction, found.clear) == (50, 1, 3)


def test_a_shaking_car_counts_many_times_without_margin_and_never_with_it():
    shaking = path([-3, 2, -2, 3, -1])
    assert len(find_crossings(*shaking, A, B, margin=0)) == 4
    assert find_crossings(*shaking, A, B, margin=20) == []


def test_a_car_that_waits_on_the_line_and_then_leaves_counts_once():
    ys = [-60, -2, 2, -2, 2, 2, 30, 60]
    (found,) = find_crossings(*path(ys), A, B, margin=45)
    assert found.frame == pytest.approx(3.5)  # the last change of side
    assert found.clear == 7


def test_beside_the_line_does_not_count():
    assert find_crossings(*path([-60, 60], x=120), A, B) == []


def test_there_and_back_is_two_crossings():
    found = find_crossings(*path([-60, 60, -60]), A, B, margin=45)
    assert [f.direction for f in found] == [1, -1]


def test_all_paths_are_sorted_by_time():
    late = np.array([[10, 50, -60], [11, 50, 60]], float)
    early = np.array([[0, 20, -60], [1, 20, 60]], float)
    single = np.array([[0, 20, -60]], float)
    found = crossings_of_all({7: late, 8: early, 9: single}, A, B)
    assert [f.path for f in found] == [8, 7]
