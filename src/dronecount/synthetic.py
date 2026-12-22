"""A made-up minute with known mistakes, so that everything after the tracker can be tested.

A road with traffic to the right and one line at x = 1000. Six vehicles pass or stop, and five
mistakes are planted. No video, no download, no detector.
"""

import numpy as np

FRAMES = 600
LINE = ((1000, 700), (1000, 400))  # +1 is to the right
SETTINGS = {"start_confidence": 0.4, "margin": 45}


def drive(first, last, x0, speed, y, size=(90, 40), frames=FRAMES):
    """frame, x, y, width, height, confidence, class of a steady drive."""
    f = np.arange(max(first, 0), min(last, frames))
    ones = np.ones(len(f))
    return np.c_[
        f, x0 + speed * (f - first), y * ones, size[0] * ones, size[1] * ones, 0.8 * ones, 3 * ones
    ]


def published(path, kind=0):
    speed = np.full(len(path), 0.0)
    return np.c_[path[:, :3], speed, np.full(len(path), kind)]


def scene():
    """Returns (our paths, published paths, boxes, what must be found)."""
    clean = drive(0, 200, 200, 8, 450)
    unseen = drive(50, 250, 200, 8, 550)  # planted 1: no box at all
    broken = drive(120, 320, 200, 8, 650)  # planted 2: our path has a hole and a new number
    doubled = drive(250, 450, 200, 8, 450)  # planted 3: a second box and path on one car
    waiting = drive(300, 600, 400, 8, 550)  # planted 4: waits on the line and its box shakes
    waiting[:, 1] = np.minimum(waiting[:, 1], 1000)
    motorcycle = drive(350, 550, 200, 8, 650, size=(35, 15))  # planted 5: no box, a motorcycle

    shaking = waiting.copy()
    on_line = shaking[:, 1] >= 1000
    shaking[on_line, 1] += np.where(np.arange(on_line.sum()) % 20 < 10, -4, 4)
    second = doubled.copy()
    second[:, 2] += 12
    ours = {
        1: clean,
        2: broken[broken[:, 1] < 990],
        3: broken[broken[:, 1] > 1010],
        4: doubled,
        5: second,
        6: shaking,
    }
    reference = {
        11: published(clean), 12: published(unseen), 13: published(broken),
        14: published(doubled), 15: published(waiting), 16: published(motorcycle, kind=3),
    }  # fmt: skip
    # columns: frame, x, y, area, confidence. The boxes of the broken path are complete.
    rows = np.concatenate([clean, broken, doubled, second, shaking])
    boxes = np.c_[rows[:, :3], rows[:, 3] * rows[:, 4], rows[:, 5]]
    expected = {
        "missed": {"detector": 1, "tracker": 1},
        "extra": {"detector": 1},
        "motorcycles_missed": 1,
    }
    return ours, reference, boxes, expected
