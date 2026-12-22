"""A short film of a scored clip with running counters. Needs `av` and a scored clip.

python scripts/make_video.py C_D1 960 1680
"""

import json
import sys
from fractions import Fraction

import av
import cv2
import numpy as np

from dronecount.camera import table_for
from dronecount.clips import FPS, pick
from dronecount.crossing import crossings_of_all
from dronecount.human import load_human
from dronecount.lines import HUMAN_LINES, load
from dronecount.paths import CONFIG, DOCS, RAW, RESULTS
from dronecount.track import as_paths, clean_boxes, make_tracks
from dronecount.viewing import LINE, OURS, write

LEFT, TOP, WIDE, HIGH = 740, 600, 2640, 760  # the part of frame 0 that is shown
SCALE, HEAD, FOOT = 0.5, 64, 26
WHITE, RED = (255, 255, 255), (60, 60, 235)
(clip,), first, last = pick(sys.argv[1:2]), int(sys.argv[2]), int(sys.argv[3])
if not (RESULTS / f"{clip.name}.json").exists():
    raise SystemExit("Score the clip first.")
settings = json.loads((CONFIG / "settings.json").read_text(encoding="utf-8"))
scored = json.loads((RESULTS / f"{clip.name}.json").read_text(encoding="utf-8"))["human"]
boxes, tables, frames = clean_boxes(clip.name, settings["nested_limit"])
rows = make_tracks(boxes, tables, frames, settings)
paths, lines, human = as_paths(rows), load(clip.name)[0], load_human(clip.name)
ours = {n: crossings_of_all(paths, *lines[n], settings["margin"]) for n in HUMAN_LINES}
wrong = {
    n: [(p["frame"], p["along_px"]) for p in scored[f"{n}, margin {settings['margin']}"]["problems"]
        if p["kind"] == "extra"]
    for n in HUMAN_LINES
}  # fmt: skip


def small(point):
    return tuple(int(v) for v in (np.asarray(point) - (LEFT, TOP)) * SCALE)


size = (int(WIDE * SCALE), int(HIGH * SCALE) + HEAD + FOOT)
out = av.open(str(DOCS / "demo.mp4"), "w", options={"movflags": "faststart"})
stream = out.add_stream("libx264", rate=Fraction(30000, 1001))
coder = stream.codec_context
coder.width, coder.height, coder.pix_fmt = *size, "yuv420p"
coder.options = {"crf": "26", "preset": "slow"}
video = cv2.VideoCapture(str(RAW / clip.video))
video.set(cv2.CAP_PROP_POS_FRAMES, first)
move = np.array([[SCALE, 0, -LEFT * SCALE], [0, SCALE, -TOP * SCALE], [0, 0, 1]])
for n in range(first, last):
    _, frame = video.read()
    view = cv2.warpPerspective(
        frame, move @ table_for(n, tables), (size[0], int(HIGH * SCALE)), flags=cv2.INTER_AREA
    )
    for row in rows[rows[:, 0] == n]:
        half = row[4:6] / 2
        cv2.rectangle(view, small(row[2:4] - half), small(row[2:4] + half), OURS, 1, cv2.LINE_AA)
    head = np.full((HEAD, size[0], 3), 40, np.uint8)
    for name, x in (("queue", 20), ("free_1", size[0] // 2 + 20)):
        cv2.line(view, small(lines[name][0]), small(lines[name][1]), LINE, 2, cv2.LINE_AA)
        fresh = [c for c in ours[name] if 0 <= n - c.clear < 12]
        for c in fresh:
            start, end = np.array(lines[name], float)
            spot = small(start + (end - start) / np.hypot(*(end - start)) * c.along)
            bad = any(abs(c.frame - f) < 2 and abs(c.along - a) < 5 for f, a in wrong[name])
            cv2.circle(view, spot, 9 + n - int(c.clear), RED if bad else WHITE, 2, cv2.LINE_AA)
        us = sum(c.clear <= n for c in ours[name])
        person = sum(h[0].frame <= n for h in human[name])
        title = "Queue line" if name == "queue" else "Moving line"
        write(head, title, (x, 40), 0.7)
        write(head, f"our counter {us}", (x + 160, 40), 0.8, (255, 170, 90))
        write(head, f"human {person}", (x + 400, 40), 0.8)
    foot = np.full((FOOT, size[0], 3), 40, np.uint8)
    credit = (
        "Video: Songdo Traffic v3 (Fonod et al.), CC BY 4.0. Cropped, drift removed, boxes added."
    )
    write(foot, f"{credit}   {n / FPS:4.1f} s", (20, 18), 0.42)
    picture = av.VideoFrame.from_ndarray(np.vstack([head, view, foot]), format="bgr24")
    picture.pts = n - first
    out.mux(stream.encode(picture))
out.mux(stream.encode())
out.close()
print("saved docs/demo.mp4")
