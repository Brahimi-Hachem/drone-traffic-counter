"""Figure: the six lines that a person counted. python scripts/plot_results.py"""

import json

import matplotlib.pyplot as plt
import numpy as np

from dronecount.clips import TEST
from dronecount.lines import HUMAN_LINES
from dronecount.paths import CONFIG, DOCS, RESULTS

margin = json.loads((CONFIG / "settings.json").read_text(encoding="utf-8"))["margin"]
names, human, ours, published, notes = [], [], [], [], []
for clip in TEST:
    result = json.loads((RESULTS / f"{clip}.json").read_text(encoding="utf-8"))
    for line in HUMAN_LINES:
        key = f"{line}, margin {margin}"
        h, p = result["human"][key], result["published_paths"][key]
        names.append(f"{clip}\n{'moving' if line == 'free_1' else 'queue'}")
        human.append(h["truth"] + h["motorcycles"])
        published.append(p["truth"] + p["motorcycles"])
        ours.append(h["counted"])
        missed = h["missed"] + h["motorcycles_missed"]
        notes.append(f"missed {missed}\nextra {h['extra']}" if missed + h["extra"] else "")

x = np.arange(len(names))
figure, axis = plt.subplots(figsize=(8.6, 4.4), layout="constrained")
series = (("human count", human, "#27323d"), ("our counter", ours, "#1c5fa8"),
          ("published paths", published, "#8fae7b"))  # fmt: skip
for i, (label, values, colour) in enumerate(series):
    bars = axis.bar(x + (i - 1) * 0.27, values, 0.25, color=colour, label=label)
    axis.bar_label(bars, fontsize=9, color="#3a4754")
for place, note, height in zip(x, notes, human, strict=True):
    axis.text(place, height + 2.2, note, ha="center", va="bottom", color="#c25700", fontsize=9.5)
axis.set_xticks(x, names)
axis.set(ylabel="vehicles over the line in 60 seconds", ylim=(0, 33))
axis.set_title("Three test clips: only three disagreements with the human count", loc="left")
axis.spines[["top", "right"]].set_visible(False)
axis.tick_params(axis="x", length=0)
axis.legend(frameon=False, ncols=3, loc="upper right")
figure.savefig(DOCS / "results.png", dpi=150)
