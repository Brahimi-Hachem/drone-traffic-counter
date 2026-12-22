"""Result files -> Markdown tables. Under 30 disagreements: numbers, no percentages."""

from dronecount.causes import CAUSES
from dronecount.scoring import causes_table

ENOUGH = 30  # with fewer disagreements a share in percent would say more than we know
TITLES = {
    "human": "Our counter against the human count",
    "published_paths": "Our counter against the published paths",
    "published_paths_against_human": "The published paths against the human count",
}
TRUTH = {"human": "Human", "published_paths": "Published", "published_paths_against_human": "Human"}


def counts(results, kind):
    """One row per clip, line and margin."""
    rows = [
        f"| Clip | Line | {TRUTH[kind]} | Missed | Extra | Motorcycles | Missed motorcycles |",
        "|---|---|---|---|---|---|---|",
    ]
    for result in results:
        for name, s in result[kind].items():
            cells = [
                s[k] for k in ("truth", "missed", "extra", "motorcycles", "motorcycles_missed")
            ]
            rows.append(f"| {result['clip']} | {name} | " + " | ".join(map(str, cells)) + " |")
    return rows


def causes(results, kind, margin):
    """Disagreements per cause, all clips together, free-flow and queue lines apart."""
    parts = {"free-flow lines": [], "queue line": []}
    for result in results:
        for name, s in result[kind].items():
            if name.endswith(f", margin {margin}"):
                part = "queue line" if name.startswith("queue") else "free-flow lines"
                parts[part] += s["problems"]
    rows = ["| Cause | " + " | ".join(f"Missed, {p} | Extra, {p}" for p in parts) + " | All |"]
    rows.append("|---" * 6 + "|")
    tables = {p: causes_table(problems) for p, problems in parts.items()}
    total = sum(n for t in tables.values() for c in t.values() for n in c.values())
    for cause in CAUSES:
        cells = [tables[p][cause][k] for p in parts for k in ("missed", "extra")]
        share = f" ({100 * sum(cells) / total:.0f}%)" if total >= ENOUGH else ""
        rows.append(f"| {cause} | " + " | ".join(map(str, cells)) + f" | {sum(cells)}{share} |")
    return rows


def report(results, margin):
    """Everything the results contain. Works with and without a human count."""
    lines = []
    for kind, title in TITLES.items():
        there = [r for r in results if r[kind]]
        if not there:
            continue
        clips = ", ".join(r["clip"] for r in there)
        lines += [f"## {title}", "", f"Clips: {clips}", "", *counts(there, kind), ""]
        if kind != "published_paths_against_human":
            lines += [f"Causes, margin {margin}, without motorcycles:", ""]
            lines += [*causes(there, kind, margin), ""]
    return "\n".join(lines)
