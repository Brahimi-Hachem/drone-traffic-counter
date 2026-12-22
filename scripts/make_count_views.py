"""Cut the videos for the human count: one steady close-up per line. Nothing is drawn on them
except the frame number. No boxes, no paths.

python scripts/make_count_views.py C_D1
"""

import hashlib
import json
import sys
from fractions import Fraction

import av
import cv2
import numpy as np

from dronecount.camera import table_for
from dronecount.clips import FPS, HEIGHT, WIDTH, pick
from dronecount.lines import HUMAN_LINES, load
from dronecount.paths import RAW, WORK

VIEW_W, VIEW_H = 1280, 720
PRACTICE_FRAMES = 450  # 15 seconds

for clip in pick(sys.argv[1:]):
    folder = WORK / clip.name / "views"
    folder.mkdir(parents=True, exist_ok=True)
    lines, _ = load(clip.name)
    tables = np.load(WORK / clip.name / "camera.npz")["tables"]
    views = {}
    for name in HUMAN_LINES:
        (ax, ay), (bx, by) = lines[name]
        left = int(np.clip((ax + bx) / 2 - VIEW_W / 2, 0, WIDTH - VIEW_W))
        top = int(np.clip((ay + by) / 2 - VIEW_H / 2, 0, HEIGHT - VIEW_H))
        out = av.open(str(folder / f"{name}.mp4"), "w", options={"movflags": "faststart"})
        stream = out.add_stream("libx264", rate=Fraction(30000, 1001))
        stream.width, stream.height, stream.pix_fmt = VIEW_W, VIEW_H, "yuv420p"
        # A full picture every 10 frames and no B-frames, so that stepping is quick and exact.
        stream.options = {"crf": "21", "preset": "veryfast", "g": "10", "bf": "0"}
        views[name] = (left, top, out, stream)
    video = cv2.VideoCapture(str(RAW / clip.video))
    last = PRACTICE_FRAMES if clip.role == "tuning" else 10**9
    n = 0
    while n < last:
        ok, frame = video.read()
        if not ok:
            break
        table = table_for(n, tables)
        for left, top, out, stream in views.values():
            shift = np.array([[1, 0, -left], [0, 1, -top], [0, 0, 1]], float)
            view = cv2.warpPerspective(frame, shift @ table, (VIEW_W, VIEW_H))
            cv2.rectangle(view, (0, 0), (92, 26), (0, 0, 0), -1)
            cv2.putText(view, str(n), (6, 20), 0, 0.65, (255, 255, 255), 1, cv2.LINE_AA)
            picture = av.VideoFrame.from_ndarray(view, format="bgr24")
            picture.pts = n
            out.mux(stream.encode(picture))
        n += 1
    for name, (left, top, out, stream) in views.items():
        out.mux(stream.encode())
        out.close()
        a, b = np.array(lines[name], float) - [left, top]
        data = (folder / f"{name}.mp4").read_bytes()
        info = {
            "clip": clip.name,
            "line": name,
            "practice": clip.role == "tuning",
            "frames": n,
            "fps": FPS,
            "a": a.tolist(),
            "b": b.tolist(),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        (folder / f"{name}.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        print(f"{clip.name} {name}: {n} frames, {len(data) / 1e6:.0f} MB")
