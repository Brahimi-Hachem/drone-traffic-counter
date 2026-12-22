"""Undo the slow drift of the hovering drone.

Every position in this project is given in the pixels of the first frame of its clip. Once per
second we match small image details with frame 0 and compute a homography: a 3 x 3 table that says
where each pixel of this frame was in frame 0. Between two of them we interpolate.
"""

import cv2
import numpy as np

STEP = 30  # one homography per 30 frames


class Aligner:
    """Finds the homography from any frame to the first frame it was given."""

    def __init__(self, first_frame, features=3000):
        self.sift = cv2.SIFT_create(features)
        self.points, self.details = self._describe(first_frame)

    def _describe(self, frame):
        grey = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        half = cv2.resize(grey, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        found, details = self.sift.detectAndCompute(half, None)
        return np.float32([f.pt for f in found]) * 2, details

    def to_first(self, frame):
        points, details = self._describe(frame)
        pairs = cv2.BFMatcher().knnMatch(details, self.details, k=2)
        good = [a for a, b in pairs if a.distance < 0.7 * b.distance]  # clearly the best match
        here = points[[m.queryIdx for m in good]]
        there = self.points[[m.trainIdx for m in good]]
        # RANSAC ignores the details that sit on moving cars: they do not agree with the ground.
        table, _ = cv2.findHomography(here, there, cv2.RANSAC, 3)
        return table


def apply(table, points):
    """Move an (n, 2) array of points with one homography."""
    points = np.asarray(points, dtype=float).reshape(-1, 2)
    if len(points) == 0:
        return points
    return cv2.perspectiveTransform(points[None], np.asarray(table, dtype=float))[0]


def to_first_frame(points, frame, tables, step=STEP):
    """Points of one frame -> pixels of frame 0. `tables[i]` belongs to frame i * step."""
    i = frame // step
    if i >= len(tables) - 1:
        return apply(tables[-1], points)
    share = (frame - i * step) / step
    return (1 - share) * apply(tables[i], points) + share * apply(tables[i + 1], points)


def table_for(frame, tables, step=STEP):
    """One homography for this frame, for moving whole pictures instead of points."""
    corners = np.float32([[0, 0], [3840, 0], [3840, 2160], [0, 2160]])
    moved = to_first_frame(corners, frame, tables, step)
    return cv2.getPerspectiveTransform(corners, np.float32(moved))
