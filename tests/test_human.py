import hashlib
import json

import pytest

from dronecount.human import NotAllowed, check_open, load_human

TEXT = (
    "line,frame,along_px,direction,motorcycle,unsure\nfree_1,12,50.0,1,0,0\nqueue,90,20.5,-1,1,0\n"
)


def lock(folder, text=TEXT, saved=None):
    (folder / "C_D1.csv").write_bytes((saved or text).encode())
    note = {"sha256": hashlib.sha256(text.encode()).hexdigest()}
    (folder / "C_D1.lock.json").write_text(json.dumps(note))


def same(_):
    return []


def test_the_tuning_clip_is_always_open(tmp_path):
    check_open("B_D1", folder=tmp_path)


def test_an_unlocked_test_clip_stays_closed(tmp_path):
    with pytest.raises(NotAllowed, match="not locked yet"):
        check_open("C_D1", open_test=True, folder=tmp_path, changed=same)


def test_a_locked_clip_still_needs_the_flag(tmp_path):
    lock(tmp_path)
    with pytest.raises(NotAllowed, match="test clip"):
        check_open("C_D1", folder=tmp_path, changed=same)
    check_open("C_D1", open_test=True, folder=tmp_path, changed=same)


def test_changed_settings_close_the_clip(tmp_path):
    lock(tmp_path)
    with pytest.raises(NotAllowed, match="settings"):
        check_open("C_D1", open_test=True, folder=tmp_path, changed=lambda _: ["settings"])


def test_giving_up_the_human_count_needs_its_own_flag(tmp_path):
    check_open("C_D1", open_test=True, no_human=True, folder=tmp_path, changed=same)


def test_an_edited_count_is_refused(tmp_path):
    lock(tmp_path, saved=TEXT.replace("50.0", "51.0"))
    with pytest.raises(NotAllowed, match="changed after"):
        check_open("C_D1", open_test=True, folder=tmp_path, changed=same)


def test_a_locked_count_is_read_back(tmp_path):
    lock(tmp_path)
    found = load_human("C_D1", tmp_path)
    crossing, motorcycle, unsure = found["queue"][0]
    assert (crossing.frame, crossing.along, crossing.direction) == (90, 20.5, -1)
    assert motorcycle and not unsure
