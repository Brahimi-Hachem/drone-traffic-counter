"""Compare two lists of crossings on one line and collect the disagreements with their causes."""

import numpy as np

from dronecount.camera import to_first_frame
from dronecount.causes import CAUSES, why_extra, why_missed
from dronecount.clips import FPS
from dronecount.crossing import crossings_of_all
from dronecount.matching import match

MOTORCYCLE = 3  # type number in the published paths


def middles(boxes, tables):
    """Boxes (frame, x1, y1, x2, y2, confidence, class) -> frame, x, y, area, confidence.

    x and y are moved to frame 0 pixels.
    """
    x, y = (boxes[:, 1] + boxes[:, 3]) / 2, (boxes[:, 2] + boxes[:, 4]) / 2
    spots = np.c_[x, y].astype(float)
    for frame in np.unique(boxes[:, 0]).astype(int):
        here = boxes[:, 0] == frame
        spots[here] = to_first_frame(spots[here], frame, tables)
    area = (boxes[:, 3] - boxes[:, 1]) * (boxes[:, 4] - boxes[:, 2])
    return np.c_[boxes[:, 0], spots, area, boxes[:, 5]]


def against_paths(line, ours, reference, boxes, frames, settings, margin):
    """Our counter and the published paths, the same line rule on both sides."""
    truth = crossings_of_all(reference, *line, margin)
    counted = crossings_of_all(ours, *line, margin)
    pairs, missed, extra = match(truth, counted, FPS)
    problems = []
    for i in missed:
        path = reference[truth[i].path]
        cause, why = why_missed(
            truth[i], line, ours, boxes, frames, settings["start_confidence"], path
        )
        problems.append(problem("missed", truth[i], cause, why, path[0, 4] == MOTORCYCLE))
    for j in extra:
        cause, why = why_extra(counted[j], line, ours, counted, pairs, frames, reference)
        problems.append(problem("extra", counted[j], cause, why))
    motorcycles = [reference[t.path][0, 4] == MOTORCYCLE for t in truth]
    return summary(motorcycles, counted, missed, problems)


def against_human(line, ours, human, boxes, frames, settings, margin):
    """Our counter and a locked human count. `human` comes from human.load_human."""
    truth, counted = [h[0] for h in human], crossings_of_all(ours, *line, margin)
    pairs, missed, extra = match(truth, counted, FPS)
    problems = []
    for i in missed:
        cause, why = why_missed(truth[i], line, ours, boxes, frames, settings["start_confidence"])
        problems.append(problem("missed", truth[i], cause, why, human[i][1]))
    for j in extra:
        cause, why = why_extra(counted[j], line, ours, counted, pairs, frames)
        problems.append(problem("extra", counted[j], cause, why))
    return summary([h[1] for h in human], counted, missed, problems)


def paths_against_human(line, reference, human, margin):
    """The published paths and a locked human count. No causes: we do not have their boxes."""
    truth, counted = [h[0] for h in human], crossings_of_all(reference, *line, margin)
    _, missed, extra = match(truth, counted, FPS)
    problems = [problem("missed", truth[i], None, None, human[i][1]) for i in missed]
    problems += [problem("extra", counted[j], None, None) for j in extra]
    return summary([h[1] for h in human], counted, missed, problems)


def problem(kind, crossing, cause, why, motorcycle=False):
    # The number of the path stays out on purpose: we do not publish single vehicles.
    return {
        "kind": kind,
        "frame": round(crossing.frame),
        "along_px": round(crossing.along),
        "direction": crossing.direction,
        "motorcycle": bool(motorcycle),
        "cause": cause,
        "why": why,
    }


def summary(motorcycles, counted, missed, problems):
    """Motorcycles of the truth are listed apart. Our counter cannot tell them from cars."""
    lost = [bool(motorcycles[i]) for i in missed]
    return {
        "truth": len(motorcycles) - sum(map(bool, motorcycles)),
        "missed": len(lost) - sum(lost),
        "extra": sum(p["kind"] == "extra" for p in problems),
        "counted": len(counted),
        "motorcycles": sum(map(bool, motorcycles)),
        "motorcycles_missed": sum(lost),
        "problems": sorted(problems, key=lambda p: p["frame"]),
    }


def causes_table(problems):
    """{cause: {"missed": n, "extra": n}} without motorcycles."""
    table = {cause: {"missed": 0, "extra": 0} for cause in CAUSES}
    for p in problems:
        if not p["motorcycle"]:
            table[p["cause"]][p["kind"]] += 1
    return table
