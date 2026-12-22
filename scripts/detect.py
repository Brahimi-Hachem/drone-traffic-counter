"""Find vehicle boxes in every frame and save them. Prints no counts.

python scripts/detect.py B_D1
"""

import sys
import time

import cv2
import numpy as np

from dronecount.clips import pick
from dronecount.detect import Detector
from dronecount.paths import RAW, WORK

detector = Detector()
for clip in pick(sys.argv[1:]):
    target = WORK / clip.name / "boxes.npz"
    if target.exists():
        print(f"{clip.name}: boxes are already saved")
        continue
    target.parent.mkdir(parents=True, exist_ok=True)
    video = cv2.VideoCapture(str(RAW / clip.video))
    rows, frame_number, began = [], 0, time.time()
    while True:
        ok, frame = video.read()
        if not ok:
            break
        boxes = detector(frame)
        rows.append(np.c_[np.full(len(boxes), frame_number), boxes].astype(np.float32))
        frame_number += 1
    # columns: frame, x1, y1, x2, y2, confidence, class. Pixels of the frame itself.
    np.savez_compressed(target, boxes=np.concatenate(rows), frames=frame_number)
    print(f"{clip.name}: {frame_number} frames in {time.time() - began:.0f} s")
