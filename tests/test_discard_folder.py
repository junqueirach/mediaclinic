"""Pure tests for discard_folder.py (v0.20.3 DF1)."""
import os

import discard_folder as df

LIB = os.path.join("Z:" + os.sep, "Filmes")
A = os.path.join(LIB, "A", "Alien (1979)")
B = os.path.join(LIB, "Brazil (1985)")


def _same(a, b):
    return os.path.splitdrive(a)[0].lower() == os.path.splitdrive(b)[0].lower()


def test_plan_keeps_the_path_inside_the_library():
    moves, refused = df.plan_moves([(A, LIB), (B, LIB)], lambda p: False, _same)
    assert refused == []
    assert moves[0]["dst"] == os.path.join(LIB, df.DISCARD_NAME, "A", "Alien (1979)")
    assert moves[1]["dst"] == os.path.join(LIB, df.DISCARD_NAME, "Brazil (1985)")
    assert df.roots_used(moves) == [os.path.join(LIB, df.DISCARD_NAME)]


def test_a_taken_name_gets_a_number():
    taken = {os.path.join(LIB, df.DISCARD_NAME, "Brazil (1985)")}
    moves, _r = df.plan_moves([(B, LIB)], lambda p: p in taken, _same)
    assert moves[0]["dst"].endswith("Brazil (1985) (2)")


def test_refusals():
    inside = os.path.join(LIB, df.DISCARD_NAME, "Old (2000)")
    other = os.path.join("Y:" + os.sep, "Other", "X (2001)")
    moves, refused = df.plan_moves([(LIB, LIB), (inside, LIB), (B, LIB), (B, LIB), (other, os.path.join("Y:" + os.sep, "Other"))],
                                   lambda p: False, lambda a, b: not a.startswith("Y:"))
    assert [m["src"] for m in moves] == [B]
    assert [w for _s, w in refused] == ["not_in_library", "already_discarded", "duplicate", "other_drive"]


def test_markers_and_helpers():
    assert df.MARKER_FILES[".ignore"] == "" and df.MARKER_FILES[".nomedia"] == ""
    assert df.MARKER_FILES[".plexignore"].splitlines() == ["*", "*/*"]
    assert df.markers_missing([".NOMEDIA", "x.txt"]) == [".ignore", ".plexignore"]
    assert df.is_discard_path(os.path.join(LIB, df.DISCARD_NAME.lower(), "X"))
    assert not df.is_discard_path(B)
    assert df.size_text(512) == "512 B" and df.size_text(3 * 1024 ** 3) == "3.0 GB"
    assert df.item_back_path(os.path.join(LIB, df.DISCARD_NAME, "A", "Alien (1979)")) == A
