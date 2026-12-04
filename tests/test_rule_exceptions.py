"""Pure tests for rule_exceptions.py (v0.20.3 EX1)."""
import pytest

import rule_exceptions as rx


class R(str):
    def __new__(cls, text, code):
        s = super().__new__(cls, text)
        s.code = code
        return s


def code_of(r):
    return getattr(r, "code", "")


def test_clean_drops_bad_entries_and_duplicates():
    data = {"version": 1, "exceptions": [{"key": "k1", "code": "video_quality_minimum", "note": "only copy"},
                                         {"key": "k1", "code": "video_quality_minimum"},
                                         {"key": "", "code": "x"}, "junk", {"key": "k2"}]}
    out = rx.clean(data)
    assert out == [{"key": "k1", "code": "video_quality_minimum", "name": "", "note": "only copy", "added": ""}]
    with pytest.raises(ValueError):
        rx.clean({"pairs": []})


def test_split_moves_only_accepted_codes():
    reasons = [R("Video quality below minimum (720p)", "video_quality_minimum"), R("Missing fanart", "missing_fanart"),
               "plain text reason"]
    kept, acc = rx.split(reasons, frozenset({"video_quality_minimum"}), code_of)
    assert [str(r) for r in acc] == ["Video quality below minimum (720p)"]
    assert [str(r) for r in kept] == ["Missing fanart", "plain text reason"]
    assert rx.split(reasons, frozenset(), code_of) == (reasons, [])


def test_status_after_accepting():
    assert rx.status_of([], []) == "ok"
    assert rx.status_of([], ["w"]) == "warning"
    assert rx.status_of(["e"], ["w"]) == "error"


def test_add_remove_rekey_index():
    ex = []
    assert rx.add(ex, "k1", "video_quality_minimum", "Movie (2001)", "no better copy", "2026-12-01")
    assert not rx.add(ex, "k1", "video_quality_minimum")             # already there
    assert not rx.add(ex, "k1", "missing_video_file")                # never acceptable
    assert rx.add(ex, "k1", "missing_fanart")
    assert rx.index(ex) == {"k1": frozenset({"video_quality_minimum", "missing_fanart"})}
    assert rx.rekey(ex, "k1", "k9", "Movie (2001) [new]") == 2
    assert {e["key"] for e in ex} == {"k9"} and ex[0]["name"] == "Movie (2001) [new]"
    assert rx.remove(ex, [("k9", "missing_fanart")]) == 1
    assert rx.payload(ex)["exceptions"][0]["code"] == "video_quality_minimum"
