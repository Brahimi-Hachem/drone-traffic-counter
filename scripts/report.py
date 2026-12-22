"""Print the tables from the saved results. python scripts/report.py test"""

import json
import sys

from dronecount.clips import pick
from dronecount.paths import CONFIG, RESULTS
from dronecount.tables import report

files = [RESULTS / f"{clip.name}.json" for clip in pick(sys.argv[1:])]
results = [json.loads(f.read_text(encoding="utf-8")) for f in files if f.exists()]
margin = json.loads((CONFIG / "settings.json").read_text(encoding="utf-8"))["margin"]
print(report(results, margin))
