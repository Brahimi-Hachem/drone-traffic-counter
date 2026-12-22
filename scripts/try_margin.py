"""Try another margin on a clip and look at the disagreements. Saves nothing.

python scripts/try_margin.py B_D1 20
"""

import argparse
import json

from dronecount.clips import pick
from dronecount.human import check_open
from dronecount.lines import load
from dronecount.paths import CONFIG
from dronecount.reference import load_paths
from dronecount.scoring import against_paths, middles
from dronecount.track import as_paths, clean_boxes, make_tracks

parser = argparse.ArgumentParser()
parser.add_argument("clip")
parser.add_argument("margin", type=float)
parser.add_argument("--open-the-test-clips", action="store_true")
args = parser.parse_args()
(clip,) = pick([args.clip])
check_open(clip.name, args.open_the_test_clips)

settings = json.loads((CONFIG / "settings.json").read_text(encoding="utf-8"))
boxes, tables, frames = clean_boxes(clip.name, settings["nested_limit"])
ours = as_paths(make_tracks(boxes, tables, frames, settings))
boxes = middles(boxes[boxes[:, 5] >= settings["lowest_confidence"]], tables)
reference = load_paths(clip, frames)
for name, line in load(clip.name)[0].items():
    s = against_paths(line, ours, reference, boxes, frames, settings, args.margin)
    print(f"{name}: published {s['truth']}, missed {s['missed']}, extra {s['extra']}")
    for p in s["problems"]:
        print(f"   {p['kind']} at frame {p['frame']}: {p['cause']} ({p['why']})")
