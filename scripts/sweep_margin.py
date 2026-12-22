"""Choose the tracker start threshold and the margin on the tuning clip only.

One queue line says little: often no car stands exactly on it. So we lay many parallel lines across
the waiting lanes of all four arms of B_D1, one every 40 pixels, and add up the disagreements.

python scripts/sweep_margin.py
"""

import json

import numpy as np

from dronecount.clips import CLIPS, FPS, TUNING
from dronecount.crossing import crossings_of_all
from dronecount.matching import match
from dronecount.paths import RESULTS
from dronecount.reference import load_paths
from dronecount.track import as_paths, clean_boxes, make_tracks

# First line (a, b) of each arm of B_D1, its shift per step (pixels) and the number of lines.
# The first line lies about 5 m behind the stop line.
ARMS = {
    "north": ((1800, 474), (2150, 520), (15.6, -36.8), 11),
    "south": ((2140, 1560), (1850, 1560), (0, 40), 13),
    "west": ((1300, 1290), (1300, 1000), (-40, 0), 26),
    "east": ((2590, 815), (2590, 1048), (40, 0), 26),
}
MARGINS = [0, 5, 10, 20, 30, 45, 60]

(name,) = TUNING
result = []
for nested in (1.0, 0.7):  # 1.0 = keep boxes inside boxes
    boxes, tables, frames = clean_boxes(name, nested)
    reference = load_paths(CLIPS[name], frames)
    for start in (0.3, 0.4, 0.5):
        settings = {"lowest_confidence": 0.15, "start_confidence": start, "lost_frames": 30}
        paths = as_paths(make_tracks(boxes, tables, frames, settings))
        for margin in MARGINS:
            total = np.zeros(4, int)
            for a, b, shift, count in ARMS.values():
                for i in range(count):
                    move = np.array(shift) * i
                    truth = crossings_of_all(reference, a + move, b + move, margin)
                    ours = crossings_of_all(paths, a + move, b + move, margin)
                    _, missed, extra = match(truth, ours, FPS)
                    total += [len(truth), len(ours), len(missed), len(extra)]
            row = dict(zip(("published", "ours", "missed", "extra"), total.tolist(), strict=True))
            choice = {"nested_limit": nested, "start_confidence": start, "margin": margin}
            result.append({**choice, **row})
            print(result[-1], flush=True)
RESULTS.mkdir(exist_ok=True)
(RESULTS / "sweep_tuning.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
