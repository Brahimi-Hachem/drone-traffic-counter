"""Two side questions: a counter without AI, and speeds. Guarded like the score.

python scripts/extras.py tuning
"""

import argparse
import json

import cv2
import numpy as np

from dronecount.baseline import moving_boxes
from dronecount.camera import table_for
from dronecount.clips import FPS, HEIGHT, WIDTH, pick
from dronecount.crossing import crossings_of_all
from dronecount.human import check_open
from dronecount.lines import load
from dronecount.matching import match
from dronecount.paths import CONFIG, RAW, RESULTS, WORK
from dronecount.reference import cut_of, load_paths
from dronecount.speed import compare
from dronecount.track import as_paths, clean_boxes, make_tracks, on_road

parser = argparse.ArgumentParser()
parser.add_argument("clips", nargs="+")
parser.add_argument("--open-the-test-clips", action="store_true")
parser.add_argument("--no-human-count", action="store_true")
args = parser.parse_args()
settings = json.loads((CONFIG / "settings.json").read_text(encoding="utf-8"))

for clip in pick(args.clips):
    check_open(clip.name, args.open_the_test_clips, args.no_human_count)
    boxes, tables, frames = clean_boxes(clip.name, settings["nested_limit"])
    lines, road = load(clip.name)
    reference = load_paths(clip, frames)

    # Speed
    ours = as_paths(make_tracks(boxes, tables, frames, settings))
    metres = float(cut_of(clip).gsd_cm) / 100
    difference, vehicles = compare(ours, reference, metres)
    speed = {
        "vehicles": vehicles,
        "moments": len(difference),
        "mean_kmh": round(float(difference.mean()), 2),
        "median_abs_kmh": round(float(np.median(np.abs(difference))), 2),
        "p95_abs_kmh": round(float(np.percentile(np.abs(difference), 95)), 2),
    }

    # Without AI: the same tracker, line rule and matching, other boxes
    median = cv2.imread(str(WORK / clip.name / "median.png"))
    video, found = cv2.VideoCapture(str(RAW / clip.video)), []
    half = np.diag([0.5, 0.5, 1.0])
    for n in range(frames):
        _, frame = video.read()
        steady = cv2.warpPerspective(
            frame, half @ table_for(n, tables), (WIDTH // 2, HEIGHT // 2), flags=cv2.INTER_AREA
        )
        found.append(moving_boxes(steady, median, n))
    found, still = np.concatenate(found), np.array([np.eye(3)] * 2)
    found = found[on_road(found, road, still)]
    simple = as_paths(make_tracks(found, still, frames, settings))
    no_ai = {}
    for name, line in lines.items():
        truth = crossings_of_all(reference, *line, settings["margin"])
        counted = crossings_of_all(simple, *line, settings["margin"])
        _, missed, extra = match(truth, counted, FPS)
        no_ai[name] = {"published": len(truth), "missed": len(missed), "extra": len(extra)}

    result = {"clip": clip.name, "speed": speed, "without_ai": no_ai}
    target = RESULTS / f"{clip.name}_extras.json"
    target.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))
