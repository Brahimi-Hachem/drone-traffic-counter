"""Speed from our paths, next to the published speed. Agreement, not accuracy."""

import numpy as np

from dronecount.causes import NEAR
from dronecount.clips import FPS

SPAN = 15  # frames before and after: the speed over about one second
SLOWEST = 5.0  # km/h. Slower is standing still, and the published speed is noisy there


def speeds(path, metres_per_pixel):
    """Rows of frame, x, y, km/h for every frame with a partner `SPAN` before and after."""
    where = {int(f): i for i, f in enumerate(path[:, 0])}
    rows = []
    for f, i in where.items():
        if f - SPAN in where and f + SPAN in where:
            step = path[where[f + SPAN], 1:3] - path[where[f - SPAN], 1:3]
            metres = np.hypot(*step) * metres_per_pixel
            rows.append((f, *path[i, 1:3], metres / (2 * SPAN / FPS) * 3.6))
    return np.array(rows).reshape(-1, 4)


def compare(ours, reference, metres_per_pixel):
    """Differences (ours minus published, km/h) and the number of published vehicles used."""
    mine = np.concatenate([speeds(p, metres_per_pixel) for p in ours.values()])
    mine = mine[np.argsort(mine[:, 0], kind="stable")]
    starts = np.searchsorted(mine[:, 0], np.arange(mine[-1, 0] + 2))
    differences, vehicles = [], set()
    for number, path in reference.items():
        for f, x, y, published in path[:, :4]:
            if not published > SLOWEST or f > mine[-1, 0]:  # also skips empty speeds
                continue
            here = mine[starts[int(f)] : starts[int(f) + 1]]
            gap = np.hypot(here[:, 1] - x, here[:, 2] - y)
            if len(gap) and gap.min() <= NEAR / 2:
                differences.append(here[gap.argmin(), 3] - published)
                vehicles.add(number)
    return np.array(differences), len(vehicles)
