"""The line rule: when does a path cross a line, and in which direction?"""

from typing import NamedTuple

import numpy as np


class Crossing(NamedTuple):
    frame: float  # when the middle passed the line, in frames (can be between two frames)
    along: float  # where on the line, in pixels from its start
    direction: int  # +1 or -1: the side it goes to
    path: int  # number of the path
    clear: float  # when it was more than the margin away from the line


def distance_to_line(points, a, b):
    """Signed distance in pixels to the line through a and b. The sign says which side."""
    a, b, points = np.asarray(a, float), np.asarray(b, float), np.asarray(points, float)
    dx, dy = b - a
    return (dx * (points[:, 1] - a[1]) - dy * (points[:, 0] - a[0])) / np.hypot(dx, dy)


def find_crossings(frames, points, a, b, margin=0.0, path=0):
    """All crossings of one path over the piece of line from a to b.

    margin = 0: every change of side counts. A stopped car whose box shakes on the line is counted
    again and again. margin > 0: a change only counts once the middle of the vehicle is more than
    `margin` pixels away on the other side. The time is the last change of side before that.
    """
    points = np.asarray(points, float)
    d = distance_to_line(points, a, b)
    a, b = np.asarray(a, float), np.asarray(b, float)
    length = np.hypot(*(b - a))
    unit = (b - a) / length
    found = []
    home = 1 if d[0] >= 0 else -1  # the side where the vehicle officially is
    change = None
    for i in range(1, len(d)):
        side = 1 if d[i] >= 0 else -1
        if side != (1 if d[i - 1] >= 0 else -1):
            change = i
        if side != home and abs(d[i]) > margin:
            share = d[change - 1] / (d[change - 1] - d[change])
            where = points[change - 1] + share * (points[change] - points[change - 1])
            along = float((where - a) @ unit)
            if 0 <= along <= length:
                when = frames[change - 1] + share * (frames[change] - frames[change - 1])
                found.append(Crossing(float(when), along, side, int(path), float(frames[i])))
            home = side
    return found


def crossings_of_all(paths, a, b, margin=0.0):
    """`paths` is {number: array with columns frame, x, y, ...}, sorted by frame."""
    found = []
    for number, path in paths.items():
        if len(path) > 1:
            found += find_crossings(path[:, 0], path[:, 1:3], a, b, margin, number)
    return sorted(found)
