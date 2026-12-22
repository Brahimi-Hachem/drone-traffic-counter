"""Download videos and published paths, one file at a time. Run again to continue.

python scripts/download.py            all four clips
python scripts/download.py test       only the test clips
"""

import sys
import time

from dronecount.clips import ZENODO, pick
from dronecount.paths import RAW
from dronecount.zipfetch import fetch_member, read_range


def say(text):
    print(time.strftime("%d %b %H:%M"), text, flush=True)


RAW.mkdir(parents=True, exist_ok=True)
clips = pick(sys.argv[1:] or ["all"])
cuts = RAW / "cuts.csv"
if not cuts.exists():
    cuts.write_bytes(read_range(f"{ZENODO}/cuts.csv/content", 0).read())
for clip in clips:
    name = f"sample_videos/{clip.video}"
    fetch_member(f"{ZENODO}/sample_videos.zip/content", name, RAW / clip.video, say)
for clip in clips:
    fetch_member(f"{ZENODO}/{clip.paths_zip}/content", clip.paths_csv, RAW / clip.paths_csv, say)
say("all files are here")
