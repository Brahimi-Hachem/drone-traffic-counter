"""Lines and road shapes of each clip, read from config/lines.json."""

import json

from dronecount.paths import CONFIG

LINE_NAMES = ("free_1", "free_2", "queue")
HUMAN_LINES = ("free_1", "queue")  # these two are counted by a person


def load(clip_name):
    """Returns ({line name: (a, b)}, [road shapes])."""
    entry = json.loads((CONFIG / "lines.json").read_text(encoding="utf-8"))[clip_name]
    return {name: tuple(map(tuple, ends)) for name, ends in entry["lines"].items()}, entry["road"]
