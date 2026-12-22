"""Pictures of single moments: the road around a crossing, with both answers drawn on it."""

import cv2
import numpy as np

from dronecount.camera import STEP, table_for
from dronecount.causes import spot_of

OURS, PUBLISHED, LINE = (255, 120, 0), (60, 200, 60), (0, 138, 255)  # blue, green, orange (BGR)


def frame_at(video, number, tables, size):
    """One steady frame. Reads from a cv2.VideoCapture."""
    video.set(cv2.CAP_PROP_POS_FRAMES, number)
    ok, frame = video.read()
    if not ok:
        raise ValueError(f"no frame {number}")
    return cv2.warpPerspective(frame, table_for(number, tables), size)


def write(picture, text, spot, scale=0.55, colour=(255, 255, 255)):
    for right, down in ((-1, 0), (1, 0), (0, -1), (0, 1)):  # a dark edge around the letters
        place = (spot[0] + right, spot[1] + down)
        cv2.putText(picture, text, place, 0, scale, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.putText(picture, text, spot, 0, scale, colour, 1, cv2.LINE_AA)


def strip(video, tables, size, line, problem, ours, reference, half=150, step=20):
    """Three moments of one disagreement next to each other: before, at and after the crossing."""
    x, y = spot_of(type("Spot", (), {"along": problem["along_px"]}), *line)
    left = int(np.clip(x - half, 0, size[0] - 2 * half))
    top = int(np.clip(y - half, 0, size[1] - 2 * half))
    views = []
    last = (len(tables) - 1) * STEP + STEP - 2
    middle = int(np.clip(problem["frame"], step, last - step))
    for number in (middle - step, middle, middle + step):
        view = frame_at(video, number, tables, size)[top : top + 2 * half, left : left + 2 * half]
        view = view.copy()
        ends = [tuple(int(v) for v in np.array(p) - (left, top)) for p in line]
        cv2.line(view, *ends, LINE, 2, cv2.LINE_AA)
        for path in ours.values():
            for row in path[path[:, 0] == number]:
                corner = row[1:3] - row[3:5] / 2 - (left, top)
                other = row[1:3] + row[3:5] / 2 - (left, top)
                cv2.rectangle(
                    view, corner.astype(int).tolist(), other.astype(int).tolist(), OURS, 2
                )
        for path in reference.values():
            for row in path[path[:, 0] == number]:
                spot = (row[1:3] - (left, top)).astype(int).tolist()
                cv2.circle(view, spot, 6, PUBLISHED, -1, cv2.LINE_AA)
        write(view, f"frame {number}", (8, 20))
        views.append(view)
        views.append(np.full((2 * half, 4, 3), 255, np.uint8))
    return np.hstack(views[:-1])
