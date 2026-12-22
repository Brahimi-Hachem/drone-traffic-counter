import pytest

from dronecount.clips import CLIPS
from dronecount.freeze import changes, fingerprint
from dronecount.lines import LINE_NAMES, load


@pytest.mark.parametrize("name", CLIPS)
def test_nothing_changed_since_the_freeze(name):
    assert changes(name) == []


def test_windows_line_endings_do_not_matter():
    assert fingerprint("a\r\nb") == fingerprint("a\nb") != fingerprint("a b")


@pytest.mark.parametrize("name", CLIPS)
def test_each_clip_has_three_lines_inside_the_picture(name):
    lines, road = load(name)
    assert set(lines) == set(LINE_NAMES)
    for (ax, ay), (bx, by) in lines.values():
        assert 0 <= min(ax, bx) and max(ax, bx) <= 3840
        assert 0 <= min(ay, by) and max(ay, by) <= 2160
    assert road
