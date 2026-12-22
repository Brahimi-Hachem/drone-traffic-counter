import numpy as np
import pytest

from dronecount.crossing import Crossing, crossings_of_all
from dronecount.scoring import against_human, against_paths, causes_table, paths_against_human
from dronecount.synthetic import FRAMES, LINE, SETTINGS, scene
from dronecount.tables import causes, report


@pytest.fixture(scope="module")
def made_up():
    return scene()


def score(made_up, margin):
    ours, reference, boxes, _ = made_up
    return against_paths(LINE, ours, reference, boxes, FRAMES, SETTINGS, margin)


def test_every_planted_mistake_gets_its_cause(made_up):
    result, expected = score(made_up, 45), made_up[3]
    table = causes_table(result["problems"])
    for kind in ("missed", "extra"):
        assert {c: n[kind] for c, n in table.items() if n[kind]} == expected[kind]
    assert result["motorcycles_missed"] == expected["motorcycles_missed"]


def test_the_margin_removes_the_shaking_car(made_up):
    without, with_margin = score(made_up, 0), score(made_up, 45)
    assert without["extra"] > 10
    assert with_margin["extra"] == 1
    assert {p["cause"] for p in without["problems"] if p["kind"] == "extra"} >= {"line rule"}


def test_the_numbers_add_up(made_up):
    for margin in (0, 45):
        r = score(made_up, margin)
        found = r["truth"] + r["motorcycles"] - r["missed"] - r["motorcycles_missed"]
        assert r["counted"] == found + r["extra"]


def human_from(reference):
    truth = crossings_of_all(reference, *LINE, 45)
    return [(Crossing(round(t.frame), t.along, t.direction, i, round(t.frame)), t.path == 16, False)
            for i, t in enumerate(truth)]  # fmt: skip


def test_the_human_table_uses_the_same_machinery(made_up):
    ours, reference, boxes, _ = made_up
    human = human_from(reference)
    result = against_human(LINE, ours, human, boxes, FRAMES, SETTINGS, 45)
    assert (result["truth"], result["missed"], result["extra"]) == (4, 2, 1)
    assert result["motorcycles_missed"] == 1
    same = paths_against_human(LINE, reference, human, 45)
    assert (same["missed"], same["extra"]) == (0, 0)


def test_the_report_reads_well_with_and_without_a_human_count(made_up):
    entry = {"queue, margin 45": score(made_up, 45)}
    result = {
        "clip": "X",
        "published_paths": entry,
        "human": {},
        "published_paths_against_human": {},
    }
    alone = report([result], 45)
    assert "human count" not in alone and "published paths" in alone
    result["human"] = entry
    assert "against the human count" in report([result], 45)


def test_no_percentages_under_thirty(made_up):
    few = {"clip": "X", "published_paths": {"queue, margin 45": score(made_up, 45)}}
    assert "%" not in "".join(causes([few], "published_paths", 45))
    many = {"clip": "X", "published_paths": {"queue, margin 45": score(made_up, 45)}}
    problems = many["published_paths"]["queue, margin 45"]["problems"]
    many["published_paths"]["queue, margin 45"]["problems"] = problems * 12
    assert "%" in "".join(causes([many], "published_paths", 45))


def test_results_never_contain_path_numbers(made_up):
    assert all("path" not in key for p in score(made_up, 0)["problems"] for key in p)
    assert np.isfinite(score(made_up, 0)["counted"])
