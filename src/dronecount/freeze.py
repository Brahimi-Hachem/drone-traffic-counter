"""Fingerprints of everything that decides a count. Written before a test clip is counted."""

import hashlib
import json
import time

from dronecount.paths import CONFIG, ROOT

FROZEN = CONFIG / "frozen.json"
RULES = [
    "config/settings.json",
    "src/dronecount/camera.py",
    "src/dronecount/crossing.py",
    "src/dronecount/detect.py",
    "src/dronecount/matching.py",
    "src/dronecount/reference.py",
    "src/dronecount/track.py",
]

# The cause rules came later, tuned on B_D1 only and frozen before any test clip was scored.
SCORING = ["src/dronecount/causes.py", "src/dronecount/scoring.py"]


def fingerprint(text):
    return hashlib.sha256(text.replace("\r\n", "\n").encode()).hexdigest()


def of_files(names):
    return {name: fingerprint((ROOT / name).read_text(encoding="utf-8")) for name in names}


def current(clip_name):
    lines = json.loads((CONFIG / "lines.json").read_text(encoding="utf-8"))[clip_name]
    return {"lines": fingerprint(json.dumps(lines, sort_keys=True)), "rules": of_files(RULES)}


def read_frozen():
    return json.loads(FROZEN.read_text(encoding="utf-8")) if FROZEN.exists() else {}


def freeze(name):
    """Freeze one clip, or "scoring" for the cause rules."""
    frozen = read_frozen()
    if name in frozen:
        raise SystemExit(f"{name} is already frozen")
    now = {"rules": of_files(SCORING)} if name == "scoring" else current(name)
    frozen[name] = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), **now}
    FROZEN.write_text(json.dumps(frozen, indent=1) + "\n", encoding="utf-8")


def changes(clip_name):
    """Names of what changed since the clip was frozen. Empty if all is as it was."""
    frozen = read_frozen()
    if clip_name not in frozen or "scoring" not in frozen:
        return ["never frozen"]
    then, now = frozen[clip_name], current(clip_name)
    old, new = (
        {**then["rules"], **frozen["scoring"]["rules"]},
        {**now["rules"], **of_files(SCORING)},
    )
    changed = [name for name in new if new[name] != old.get(name)]
    return changed + (["lines"] if now["lines"] != then["lines"] else [])
