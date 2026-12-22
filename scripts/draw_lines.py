"""Draw the chosen lines on the median image, to check them by eye.

python scripts/draw_lines.py B_D1
"""

import sys

import cv2
import numpy as np

from dronecount.clips import pick
from dronecount.lines import load
from dronecount.paths import WORK

COLOURS = {"free_1": (80, 220, 80), "free_2": (80, 220, 80), "queue": (0, 140, 255)}
for clip in pick(sys.argv[1:]):
    lines, road = load(clip.name)
    picture = cv2.imread(str(WORK / clip.name / "median.png"))
    for shape in road:
        cv2.polylines(picture, [np.int32(shape) // 2], True, (255, 255, 0), 1, cv2.LINE_AA)
    for name, (a, b) in lines.items():
        a, b = np.array(a) / 2, np.array(b) / 2
        cv2.line(picture, a.astype(int).tolist(), b.astype(int).tolist(), COLOURS[name], 3)
        dx, dy = (b - a) / np.hypot(*(b - a))
        tip = (a + b) / 2 + 40 * np.array([-dy, dx])  # the +1 side
        middle = ((a + b) / 2).astype(int).tolist()
        cv2.arrowedLine(picture, middle, tip.astype(int).tolist(), COLOURS[name], 2)
        cv2.putText(picture, name, (tip + 5).astype(int).tolist(), 0, 0.7, (255, 255, 255), 2)
    cv2.imwrite(str(WORK / clip.name / "lines.png"), picture)
    print("saved", WORK / clip.name / "lines.png")
