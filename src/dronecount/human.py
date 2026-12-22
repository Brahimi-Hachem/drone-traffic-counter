"""The locked human counts, and the guard in front of every test clip."""

import csv
import hashlib
import json

from dronecount.clips import CLIPS
from dronecount.crossing import Crossing
from dronecount.freeze import changes
from dronecount.paths import RESULTS

HUMAN = RESULTS / "human"


class NotAllowed(SystemExit):
    """Stops the program with a sentence instead of a score."""


def is_locked(clip_name, folder=None):
    return ((folder or HUMAN) / f"{clip_name}.lock.json").exists()


def check_open(clip_name, open_test=False, no_human=False, folder=None, changed=changes):
    """Raise unless this clip may be scored. Every script that shows a count calls this first.

    The tuning clip is always open. A test clip needs three things: the settings, rules and lines
    are the frozen ones, the human count is locked, and the person at the keyboard says so.
    """
    if CLIPS[clip_name].role == "tuning":
        return
    different = changed(clip_name)
    if different:
        raise NotAllowed(f"{clip_name}: not as frozen: {', '.join(different)}")
    if not open_test:
        raise NotAllowed(f"{clip_name} is a test clip. It opens only with --open-the-test-clips.")
    if is_locked(clip_name, folder):
        load_human(clip_name, folder)  # also checks the fingerprint
    elif not no_human:
        raise NotAllowed(
            f"{clip_name}: the human count is not locked yet. If there will never be one, "
            "add --no-human-count. After that it cannot be counted blind any more."
        )


def load_human(clip_name, folder=None):
    """{line name: [(Crossing, is it a motorcycle, was the person unsure)]} of a locked count."""
    folder = folder or HUMAN
    note = json.loads((folder / f"{clip_name}.lock.json").read_text(encoding="utf-8"))
    data = (folder / f"{clip_name}.csv").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != note["sha256"]:
        raise NotAllowed(f"{clip_name}: the count was changed after it was locked")
    found = {"free_1": [], "queue": []}
    for number, row in enumerate(csv.DictReader(data.decode().splitlines())):
        frame = float(row["frame"])
        crossing = Crossing(frame, float(row["along_px"]), int(row["direction"]), number, frame)
        found[row["line"]].append((crossing, row["motorcycle"] == "1", row["unsure"] == "1"))
    return found
