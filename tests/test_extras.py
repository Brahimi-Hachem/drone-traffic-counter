import numpy as np
import pytest

from dronecount.baseline import moving_boxes
from dronecount.clips import FPS
from dronecount.speed import compare, speeds
from dronecount.synthetic import drive, published


def test_a_bright_block_on_an_empty_road_is_found_at_full_size():
    road = np.full((200, 300, 3), 90, np.uint8)
    frame = road.copy()
    frame[100:120, 50:95] = 230
    (row,) = moving_boxes(frame, road, 7)
    assert row[0] == 7
    assert row[1:5] == pytest.approx([100, 200, 190, 240], abs=6)


def test_a_car_that_is_part_of_the_median_is_invisible():
    road = np.full((200, 300, 3), 90, np.uint8)
    road[100:120, 50:95] = 230
    assert len(moving_boxes(road.copy(), road, 0)) == 0


def test_speed_by_hand():
    path = drive(0, 100, 200, 8, 450)  # 8 pixels per frame, 5 cm per pixel: 0.4 m per frame
    assert speeds(path, 0.05)[:, 3] == pytest.approx(0.4 * FPS * 3.6)


def test_speed_agreement_uses_the_same_vehicle():
    path, other = drive(0, 100, 200, 8, 450), drive(0, 100, 200, 2, 900)
    truth = published(path)
    truth[:, 3] = 40.0
    difference, vehicles = compare({1: path, 2: other}, {5: truth}, 0.05)
    assert vehicles == 1
    assert difference == pytest.approx(0.4 * FPS * 3.6 - 40)
