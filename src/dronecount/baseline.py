"""A counter without AI: what differs from the empty road is a moving vehicle.

It uses the median image of the clip. A car that waits for most of the minute becomes a part of the
"empty" road, so this method cannot see it. That is the point of the comparison.
"""

import cv2
import numpy as np

DIFFERENCE = 30  # grey levels
SMALLEST, LARGEST = 200, 12000  # pixels of the half-size picture


def moving_boxes(steady_half_frame, median, frame_number):
    """Rows of frame, x1, y1, x2, y2, confidence, class in full-size pixels of frame 0."""
    difference = cv2.absdiff(steady_half_frame, median).max(axis=2)
    mask = (cv2.GaussianBlur(difference, (5, 5), 0) > DIFFERENCE).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))  # drop specks
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))  # close windows
    _, _, blobs, _ = cv2.connectedComponentsWithStats(mask)
    x, y, w, h, area = blobs[1:].T  # blob 0 is the background
    good = (area > SMALLEST) & (area < LARGEST)
    ones = np.ones(good.sum())
    box = 2.0 * np.c_[x, y, x + w, y + h][good]
    return np.c_[ones * frame_number, box, ones, ones * 3]
