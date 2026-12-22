import csv
import hashlib
import importlib.util
import json

import pytest

from dronecount.paths import ROOT

spec = importlib.util.spec_from_file_location("count_tool", ROOT / "scripts" / "count_tool.py")
count_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(count_tool)


@pytest.fixture
def store(tmp_path):
    for clip in ("B_D1", "C_D1"):
        folder = tmp_path / "data" / "work" / clip / "views"
        folder.mkdir(parents=True)
        for line in count_tool.LINES:
            info = {"frames": 100, "a": [0, 0], "b": [200, 0], "sha256": "x"}
            info["practice"] = clip == "B_D1"
            (folder / f"{line}.json").write_text(json.dumps(info))
    return count_tool.Store(tmp_path)


def draft(seen=99, **change):
    mark = {"frame": 12, "along_px": 50, "direction": 1, "motorcycle": False, "unsure": False}
    return {"marks": [{**mark, **change}], "seen": seen, "seconds": 90}


def test_a_draft_comes_back_after_a_restart(store, tmp_path):
    store.save("C_D1", "queue", draft(motorcycle=True))
    again = count_tool.Store(tmp_path).draft("C_D1", "queue")
    assert again["marks"][0]["motorcycle"] is True
    assert again["seen"] == 99


def test_lock_needs_both_lines_watched(store):
    store.save("C_D1", "free_1", draft())
    store.save("C_D1", "queue", draft(seen=40))
    with pytest.raises(ValueError, match="Watch queue"):
        store.lock("C_D1")


def test_a_locked_count_has_a_true_fingerprint_and_cannot_change(store):
    for line in count_tool.LINES:
        store.save("C_D1", line, draft())
    note = store.lock("C_D1")
    data = (store.locked / "C_D1.csv").read_bytes()
    assert hashlib.sha256(data).hexdigest() == note["sha256"]
    rows = list(csv.DictReader(data.decode().splitlines()))
    assert [row["line"] for row in rows] == ["free_1", "queue"]
    with pytest.raises(PermissionError):
        store.save("C_D1", "queue", draft())
    with pytest.raises(PermissionError):
        store.lock("C_D1")


def test_practice_is_never_locked(store):
    with pytest.raises(ValueError, match="Practice"):
        store.lock("B_D1")


def test_the_tool_never_opens_results():
    text = (ROOT / "scripts" / "count_tool.py").read_text(encoding="utf-8")
    for word in ("boxes.npz", "PM5.csv", "camera.npz", "import dronecount", "from dronecount"):
        assert word not in text
