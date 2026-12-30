"""A file is replaced in one step by two tools, each with code of its own: tools/worklog.py has to run alone (its hooks start it
with `python3 -I`), so it cannot use the one of tools/board_file.py. These tests hold the two together."""
import os
import stat

import pytest

from tools import board_file, worklog

SWAPS = {"board_file": lambda target, text: board_file.write(target, text.removesuffix("\n")), "worklog": worklog.swap_in}
both = pytest.mark.parametrize("swap", SWAPS.values(), ids=SWAPS)


@both
def test_the_whole_new_text_stands_there_and_nothing_else(tmp_path, swap):
    target = tmp_path / "developer.json"
    for text in ("one\n", "\u05e9\u05dc\u05d5\u05dd\n"):
        swap(target, text)
        assert target.read_bytes() == text.encode("utf-8") and os.listdir(tmp_path) == ["developer.json"]


@both
@pytest.mark.skipif(os.name == "nt", reason="Windows has other rights")
def test_an_old_file_keeps_its_rights_and_a_new_one_is_its_writers_alone(tmp_path, swap):
    target = tmp_path / "developer.json"
    swap(target, "one\n")
    assert stat.S_IMODE(target.stat().st_mode) == 0o600
    target.chmod(0o640)
    swap(target, "two\n")
    assert stat.S_IMODE(target.stat().st_mode) == 0o640


@both
def test_when_it_cannot_be_replaced_the_old_one_stays_whole_after_the_same_patience(tmp_path, swap, monkeypatch):
    target, tried, waited = tmp_path / "developer.json", [], []
    swap(target, "one\n")

    def refused(source, place):
        tried.append(os.path.basename(source))
        raise PermissionError
    monkeypatch.setattr(os, "replace", refused)
    monkeypatch.setattr("time.sleep", waited.append)
    with pytest.raises(PermissionError):
        swap(target, "two\n")
    assert target.read_text() == "one\n" and os.listdir(tmp_path) == ["developer.json"]
    assert len(tried) == board_file.TRIES and waited == [board_file.PAUSE] * (board_file.TRIES - 1)
    assert all(name.startswith(".") and name.endswith(".tmp") for name in tried)       # what the service never reads


@both
def test_a_link_is_replaced_and_what_it_points_to_is_left_alone(tmp_path, swap):
    other, target = tmp_path / "other.json", tmp_path / "developer.json"
    other.write_text("mine\n")
    try:
        target.symlink_to(other)
    except OSError:
        pytest.skip("links cannot be made here")
    swap(target, "one\n")
    assert other.read_text() == "mine\n" and not target.is_symlink() and target.read_text() == "one\n"
