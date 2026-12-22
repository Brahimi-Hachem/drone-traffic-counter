"""Pair two lists of crossings, one to one."""

import numpy as np
from scipy.optimize import linear_sum_assignment

MAX_SECONDS = 3.0
MAX_PIXELS = 60.0  # about 3.3 m, one lane


def seconds_apart(one, two, fps):
    """Time between two crossings. A car that waits on the line has a long crossing, not a point."""
    return max(0.0, one.frame - two.clear, two.frame - one.clear) / fps


def match(truth, counted, fps, max_seconds=MAX_SECONDS, max_pixels=MAX_PIXELS):
    """Returns (pairs, missed, extra) as positions in the two lists.

    Two crossings can only be a pair if direction, time and place agree. As many pairs as possible
    are made, and among those the closest ones.
    """
    if not truth or not counted:
        return [], list(range(len(truth))), list(range(len(counted)))
    impossible = 1000.0
    cost = np.full((len(truth), len(counted)), impossible)
    for i, t in enumerate(truth):
        for j, c in enumerate(counted):
            seconds = seconds_apart(t, c, fps)
            pixels = abs(t.along - c.along)
            if t.direction == c.direction and seconds <= max_seconds and pixels <= max_pixels:
                cost[i, j] = seconds / max_seconds + pixels / max_pixels
    rows, columns = linear_sum_assignment(cost)
    pairs = [
        (int(i), int(j)) for i, j in zip(rows, columns, strict=True) if cost[i, j] < impossible
    ]
    missed = sorted(set(range(len(truth))) - {i for i, _ in pairs})
    extra = sorted(set(range(len(counted))) - {j for _, j in pairs})
    return pairs, missed, extra
