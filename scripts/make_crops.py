"""One picture per disagreement of the scored test clips, for checking by eye.

python scripts/make_crops.py test

Blue boxes: our counter. Green dots: published paths. Orange: the line.
"""

import json
import sys

import cv2
import numpy as np

from dronecount.clips import HEIGHT, WIDTH, pick
from dronecount.lines import load
from dronecount.paths import CONFIG, DOCS, RAW, RESULTS
from dronecount.reference import load_paths
from dronecount.track import as_paths, clean_boxes, make_tracks
from dronecount.viewing import strip, write

AGAINST = {"human": "human count", "published_paths": "published paths"}
settings = json.loads((CONFIG / "settings.json").read_text(encoding="utf-8"))
folder = DOCS / "disagreements"
folder.mkdir(parents=True, exist_ok=True)
for clip in pick(sys.argv[1:]):
    saved = RESULTS / f"{clip.name}.json"
    if not saved.exists():
        continue  # only clips that were scored: this script opens nothing by itself
    result = json.loads(saved.read_text(encoding="utf-8"))
    cases = {}
    for kind, name in AGAINST.items():
        for key, s in result[kind].items():
            line, margin = key.split(", margin ")
            if int(margin) == settings["margin"]:
                for p in s["problems"]:
                    cases.setdefault((line, p["kind"], p["frame"] // 15), []).append((name, p))
    if not cases:
        continue
    boxes, tables, frames = clean_boxes(clip.name, settings["nested_limit"])
    ours = as_paths(make_tracks(boxes, tables, frames, settings))
    reference, lines = load_paths(clip, frames), load(clip.name)[0]
    video = cv2.VideoCapture(str(RAW / clip.video))
    for (line, _, _), found in cases.items():
        p = found[0][1]
        picture = strip(video, tables, (WIDTH, HEIGHT), lines[line], p, ours, reference)
        bar = np.zeros((26 * len(found), picture.shape[1], 3), np.uint8)
        for i, (name, q) in enumerate(found):
            text = f"{clip.name} {line}, {q['kind']} against the {name}. {q['cause']}: {q['why']}"
            write(bar, text, (8, 18 + 26 * i), 0.5)
        target = folder / f"{clip.name}_{line}_{p['kind']}_{p['frame']}.jpg"
        cv2.imwrite(str(target), np.vstack([bar, picture]), [cv2.IMWRITE_JPEG_QUALITY, 88])
        print("saved", target.name)
