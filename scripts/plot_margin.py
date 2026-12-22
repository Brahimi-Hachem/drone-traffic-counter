"""Figure: how the margin removes extra crossings on the tuning clip."""

import json

import matplotlib.pyplot as plt

from dronecount.paths import CONFIG, DOCS, RESULTS

settings = json.loads((CONFIG / "settings.json").read_text(encoding="utf-8"))
rows = json.loads((RESULTS / "sweep_tuning.json").read_text(encoding="utf-8"))
rows = [
    r
    for r in rows
    if r["start_confidence"] == settings["start_confidence"]
    and r["nested_limit"] == settings["nested_limit"]
]
margins = [r["margin"] for r in rows]
figure, axis = plt.subplots(figsize=(7.5, 4.2), layout="constrained")
axis.plot(margins, [r["extra"] for r in rows], "o-", color="#c25700")
axis.plot(margins, [r["missed"] for r in rows], "o-", color="#1c5fa8")
axis.annotate("extra", (margins[1], rows[1]["extra"]), (10, 6), textcoords="offset points",
              color="#c25700", fontsize=12)  # fmt: skip
axis.annotate("missed", (margins[-1], rows[-1]["missed"]), (-18, 10), textcoords="offset points",
              color="#1c5fa8", fontsize=12)  # fmt: skip
axis.axvline(settings["margin"], color="#8a97a3", linestyle=":", linewidth=1.5)
axis.annotate("chosen", (settings["margin"], max(r["extra"] for r in rows) * 0.9), (5, 0),
              textcoords="offset points", color="#5b6b7b")  # fmt: skip
axis.set(xlabel="margin on both sides of the line (pixels, 45 = about half a car)", ylim=0,
         ylabel="disagreements, 76 lines together")  # fmt: skip
axis.set_title("Tuning clip: a margin removes most double counts", loc="left")
axis.spines[["top", "right"]].set_visible(False)
DOCS.mkdir(exist_ok=True)
figure.savefig(DOCS / "margin_sweep.png", dpi=150)
