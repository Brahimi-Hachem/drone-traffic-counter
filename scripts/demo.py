"""Run the scorer on the made-up minute. Needs no download and no graphics card."""

from dronecount.scoring import against_paths
from dronecount.synthetic import FRAMES, LINE, SETTINGS, scene
from dronecount.tables import report

ours, reference, boxes, _ = scene()
result = {"clip": "made-up", "human": {}, "published_paths_against_human": {}}
result["published_paths"] = {
    f"queue, margin {m}": against_paths(LINE, ours, reference, boxes, FRAMES, SETTINGS, m)
    for m in (0, SETTINGS["margin"])
}
print("Made-up data. The words 'published paths' stand for the made-up truth.\n")
print(report([result], SETTINGS["margin"]))
