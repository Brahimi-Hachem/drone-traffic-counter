"""Score clips and save the result. The tuning clip is open, test clips are guarded.

python scripts/score.py tuning
python scripts/score.py C_D1 --open-the-test-clips
"""

import argparse
import json
import time

from dronecount.clips import pick
from dronecount.human import check_open, is_locked, load_human
from dronecount.lines import HUMAN_LINES, load
from dronecount.paths import CONFIG, RESULTS
from dronecount.reference import load_paths
from dronecount.scoring import against_human, against_paths, middles, paths_against_human
from dronecount.track import as_paths, clean_boxes, make_tracks

parser = argparse.ArgumentParser()
parser.add_argument("clips", nargs="+")
parser.add_argument("--open-the-test-clips", action="store_true")
parser.add_argument("--no-human-count", action="store_true")
args = parser.parse_args()
settings = json.loads((CONFIG / "settings.json").read_text(encoding="utf-8"))

for clip in pick(args.clips):
    check_open(clip.name, args.open_the_test_clips, args.no_human_count)
    target = RESULTS / f"{clip.name}.json"
    if clip.role == "test" and target.exists():
        raise SystemExit(f"{clip.name} is already scored. A test clip is scored once.")
    boxes, tables, frames = clean_boxes(clip.name, settings["nested_limit"])
    ours = as_paths(make_tracks(boxes, tables, frames, settings))
    boxes = middles(boxes[boxes[:, 5] >= settings["lowest_confidence"]], tables)
    reference = load_paths(clip, frames)
    human = load_human(clip.name) if clip.role == "test" and is_locked(clip.name) else None
    lines, _ = load(clip.name)
    result = {
        "clip": clip.name,
        "role": clip.role,
        "scored_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "published_paths": {},
        "human": {},
        "published_paths_against_human": {},
    }
    for name, line in lines.items():
        for margin in (0, settings["margin"]):
            key = f"{name}, margin {margin}"
            common = (boxes, frames, settings, margin)
            result["published_paths"][key] = against_paths(line, ours, reference, *common)
            if human is not None and name in HUMAN_LINES:
                result["human"][key] = against_human(line, ours, human[name], *common)
                result["published_paths_against_human"][key] = paths_against_human(
                    line, reference, human[name], margin
                )
    target.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(f"{clip.name}: saved {target.name}")
