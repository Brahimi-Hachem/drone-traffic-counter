"""Camera drift and the median image of a clip. No detector, no counting.

python scripts/prepare_clip.py B_D1
"""

import sys

import cv2
import numpy as np

from dronecount.camera import STEP, Aligner, apply
from dronecount.clips import HEIGHT, WIDTH, pick
from dronecount.paths import RAW, WORK

for clip in pick(sys.argv[1:]):
    folder = WORK / clip.name
    folder.mkdir(parents=True, exist_ok=True)
    video = cv2.VideoCapture(str(RAW / clip.video))
    tables, pictures, frame_number = [], [], 0
    while video.grab():
        if frame_number % STEP == 0:
            _, frame = video.retrieve()
            if frame_number == 0:
                aligner = Aligner(frame)
                tables.append(np.eye(3))
                cv2.imwrite(str(folder / "first_frame.jpg"), frame)
            else:
                tables.append(aligner.to_first(frame))
            still = cv2.warpPerspective(frame, tables[-1], (WIDTH, HEIGHT))
            pictures.append(cv2.resize(still, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA))
        frame_number += 1
    # The middle value of 60 moments: what stands in a place most of the time, usually the road.
    median = np.median(np.stack(pictures), axis=0).astype(np.uint8)
    cv2.imwrite(str(folder / "median.png"), median)
    np.savez(folder / "camera.npz", tables=np.array(tables), frames=frame_number)
    centre = np.array([[WIDTH / 2, HEIGHT / 2]])
    drift = [float(np.hypot(*(apply(t, centre) - centre)[0])) for t in tables]
    print(f"{clip.name}: {frame_number} frames, largest drift at the centre {max(drift):.1f} px")
