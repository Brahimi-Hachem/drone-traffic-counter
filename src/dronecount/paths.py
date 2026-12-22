"""Where everything lives."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"  # downloaded files, not in Git
WORK = ROOT / "data" / "work"  # saved boxes, camera positions, tracks, not in Git
CONFIG = ROOT / "config"
RESULTS = ROOT / "results"
DOCS = ROOT / "docs"
