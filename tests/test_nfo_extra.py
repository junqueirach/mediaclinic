"""Pure tests for nfo_extra.py (v0.20.3 NF1)."""
import pytest

import nfo_extra as nx


def test_stray_names():
    names = ["movie.nfo", "Movie (2001).nfo", "Movie.2001.1080p.BluRay-GRP.nfo", "set.nfo", "notes.txt"]
    assert nx.stray(names, ["movie.nfo", "Movie (2001).nfo"]) == ["Movie.2001.1080p.BluRay-GRP.nfo"]
    # one NFO alone: Kodi reads it whatever its name — never stray
    assert nx.stray(["Movie.2001-GRP.nfo"], []) == []
    assert nx.stray(["movie.nfo", "tvshow.nfo"], ["movie.nfo"]) == []


def test_plan_multi_keeps_the_one_in_use():
    r = [("movie.nfo", "/m/movie.nfo"), ("Movie (2001).nfo", "/m/Movie (2001).nfo")]
    p = nx.plan("multi", r, [], {"/m/Movie (2001).nfo": 2048})
    assert p == {"keep": "movie.nfo", "delete": [("Movie (2001).nfo", "/m/Movie (2001).nfo", 2048)]}


def test_plan_stray():
    p = nx.plan("stray", [("movie.nfo", "/m/movie.nfo")], [("x-GRP.nfo", "/m/x-GRP.nfo")])
    assert p == {"keep": "movie.nfo", "delete": [("x-GRP.nfo", "/m/x-GRP.nfo", 0)]}
    with pytest.raises(ValueError):
        nx.plan("other", [], [])
