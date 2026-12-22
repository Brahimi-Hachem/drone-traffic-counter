"""Name one cause for every disagreement, by a written rule. The first rule that fits wins.

Causes
    detector           no usable box, a box on half a vehicle, two boxes on one vehicle,
                       or a box where no vehicle is known
    tracker            the boxes are good, but the path breaks, jumps or starts again
    line rule          a good path on both sides, and still counted differently
    reference suspect  the published path itself starts, ends or jumps here
    unclear            no rule fits cleanly

A rule can be wrong, and a vehicle can have two problems. Only the first one is named.
"""

import numpy as np

from dronecount.clips import HEIGHT, WIDTH
from dronecount.crossing import distance_to_line

NEAR = 60.0  # pixels between two middles that we call "the same place" (3 m)
WINDOW = 30  # frames before and after the crossing (1 second)
EDGE = 120.0  # pixels: closer to the border of the picture, paths may start and end
FASTEST = 35.0  # pixels per frame, about 200 km/h: anything faster is a jump
HALF = 0.5
CUT = 0.6  # a box smaller than this share of the largest one covers only a part of the vehicle
OPENING = 10  # a path that starts in the first frames of the clip did not break

CAUSES = ["detector", "tracker", "line rule", "reference suspect", "unclear"]


def part(path, first, last):
    """Rows of a path between two frames."""
    return path[(path[:, 0] >= first) & (path[:, 0] <= last)]


def share_near(positions, path):
    """In which share of the frames of `positions` is `path` at the same place?"""
    if len(positions) == 0:
        return 0.0
    _, i, j = np.intersect1d(positions[:, 0], path[:, 0], return_indices=True)
    gap = np.hypot(*(positions[i, 1:3] - path[j, 1:3]).T)
    return float((gap <= NEAR).sum() / len(positions))


def ends_inside(path, first, last, frames):
    """Does this path start or end between the two frames, away from the border?"""
    for row in (path[0], path[-1]):
        x, y = row[1:3]
        inside = EDGE < x < WIDTH - EDGE and EDGE < y < HEIGHT - EDGE
        if inside and first <= row[0] <= last and OPENING < row[0] < frames - 1:
            return True
    return False


def jumps(piece):
    """Does it move faster than any car between two of its moments?"""
    if len(piece) < 2:
        return False
    speed = np.hypot(*np.diff(piece[:, 1:3], axis=0).T) / np.diff(piece[:, 0])
    return bool(speed.max() > FASTEST)


def is_cut(sizes):
    """Is one of these box areas much smaller than the largest?"""
    return len(sizes) > 0 and min(sizes) < CUT * max(sizes)


def spot_of(crossing, a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a + (b - a) / np.hypot(*(b - a)) * crossing.along


def why_missed(crossing, line, ours, boxes, frames, start_confidence, truth_path=None):
    """A crossing of the truth without a partner.

    `boxes` has the columns frame, x, y, area, confidence (middles in frame 0 pixels).
    `truth_path` is the published path. A human count has none: then only the place is known.
    """
    a, b = line
    first, last = crossing.frame - WINDOW, crossing.clear + WINDOW
    if truth_path is None:
        moments = np.arange(np.ceil(crossing.frame - 5), crossing.frame + 6)
        moments = moments[(moments >= 0) & (moments < frames)]
        positions = np.c_[moments, np.tile(spot_of(crossing, a, b), (len(moments), 1))]
    else:
        positions = part(truth_path, first, last)[:, :3]
        if len(truth_path) < WINDOW or jumps(positions):
            return "reference suspect", "the published path is very short or jumps at the line"
    seen, surest, sizes = [], 0.0, []
    for frame, x, y in positions:
        here = boxes[boxes[:, 0] == frame]
        here = here[np.hypot(here[:, 1] - x, here[:, 2] - y) <= NEAR]
        seen.append(len(here) > 0)
        if len(here):
            surest = max(surest, here[:, 4].max())
            sizes.append(here[:, 3].max())
    seen, before = np.array(seen), positions[:, 0] <= crossing.frame
    for name, side in (("before", before), ("after", ~before)):
        if side.any() and seen[side].mean() < HALF:
            return "detector", f"a box in under half of the frames {name} the line"
    if surest < start_confidence:
        return "detector", "all boxes on it are too unsure to start a path"
    if truth_path is not None and is_cut(sizes):
        return "detector", "for a while the box covers only a part of the vehicle"
    for path in ours.values():
        piece = part(path, first, last)
        if len(piece) == 0 or share_near(positions, path) < HALF:
            continue
        side = distance_to_line(piece[:, 1:3], a, b) * crossing.direction
        if side.min() < 0 < side.max():
            if ends_inside(path, first, last, frames) or jumps(piece):
                return "tracker", "our path starts, ends or jumps at the line"
            return "line rule", "our path passes the line but was not counted here"
    return "tracker", "good boxes, but no path follows the vehicle over the line"


def why_extra(crossing, line, ours, counted, pairs, frames, reference=None):
    """One of our crossings without a partner.

    `counted` are our crossings, `pairs` the matches (truth position, our position).
    `reference` are the published paths, or None for a human count.
    """
    path = ours[crossing.path]
    first, last = crossing.frame - WINDOW, crossing.clear + WINDOW
    piece = part(path, first, last)
    for other in (counted[j] for _, j in pairs):
        if other.direction != crossing.direction or abs(other.along - crossing.along) > NEAR:
            continue
        if other.path == crossing.path:
            return "line rule", "one path was counted twice"
        if abs(other.frame - crossing.frame) > 3 * WINDOW:
            continue
        if share_near(piece, ours[other.path]) >= HALF:
            return "detector", "two boxes on the same vehicle at the same time"
        if ends_inside(path, first, last, frames):
            return "tracker", "the path broke and a new one was counted again"
    if reference is not None:
        shares = {number: share_near(piece, other) for number, other in reference.items()}
        number = max(shares, key=shares.get, default=None)
        if number is None or shares[number] < HALF:
            for other in reference.values():
                if not ends_inside(other, first, last, frames):
                    continue
                gaps = [np.hypot(*(piece[:, 1:3] - end[1:3]).T).min() for end in other[[0, -1]]]
                if min(gaps) <= NEAR:
                    return "reference suspect", "a published path starts or ends here"
            if shares and shares[number] > 0.2:
                return "unclear", "a published vehicle is here for a part of the time"
            return "detector", "no published vehicle is here"
        if ends_inside(reference[number], first, last, frames) or jumps(
            part(reference[number], first, last)
        ):
            return "reference suspect", "the published path starts, ends or jumps at the line"
    if is_cut(piece[:, 3] * piece[:, 4]):
        return "detector", "for a while the box covers only a part of the vehicle"
    if ends_inside(path, first, last, frames) or jumps(piece):
        return "tracker", "our path starts, ends or jumps at the line"
    if reference is None:
        return "unclear", "needs a look: a good path that the human count does not have"
    return "line rule", "same vehicle, but only our path passes the line clearly"
