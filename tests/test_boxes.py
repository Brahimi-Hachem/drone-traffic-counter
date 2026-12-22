import numpy as np

from dronecount.camera import to_first_frame
from dronecount.detect import drop_duplicates, drop_nested, tile_corners


def box(x1, y1, x2, y2, confidence):
    return [x1, y1, x2, y2, confidence, 3]


def test_tiles_cover_the_whole_picture():
    covered = np.zeros((1080, 1920), bool)
    for x, y in tile_corners(1920, 1080):
        assert x + 512 <= 1920 and y + 512 <= 1080
        covered[y : y + 512, x : x + 512] = True
    assert covered.all()


def test_two_boxes_on_one_car_become_one():
    boxes = np.array([box(0, 0, 100, 40, 0.5), box(5, 0, 105, 40, 0.9), box(300, 0, 400, 40, 0.4)])
    assert drop_duplicates(boxes)[:, 4].tolist() == [0.9, 0.4]


def test_a_cabin_inside_a_truck_is_dropped_but_a_neighbour_stays():
    truck, cabin, neighbour = (
        box(0, 0, 200, 50, 0.8),
        box(150, 0, 205, 50, 0.6),
        box(0, 60, 200, 110, 0.3),
    )
    boxes = np.array([truck, cabin, neighbour])
    assert drop_duplicates(boxes).shape[0] == 3  # the usual overlap test keeps the cabin
    assert drop_nested(boxes, 0.7).tolist() == [True, False, True]


def test_drift_is_shared_between_two_known_frames():
    right_by_30 = np.array([[1, 0, 30], [0, 1, 0], [0, 0, 1]], float)
    tables = [np.eye(3), right_by_30]
    assert to_first_frame([[10, 10]], 10, tables, step=30).tolist() == [[20, 10]]
