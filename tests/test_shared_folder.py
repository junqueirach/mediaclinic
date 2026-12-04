"""Pure tests for shared_folder.py (v0.20.3 F6: several movies in one folder)."""
import shared_folder as sf

GB = 1 << 30


def _plan(names, sizes=None, folder="Shared"):
    sizes = sizes or {}
    vids = [(n, sizes.get(n, 2 * GB)) for n in names if n.lower().endswith((".mkv", ".mp4", ".avi"))]
    return sf.plan(names, vids, folder)


def test_one_movie_is_not_shared():
    assert _plan(["Alien (1979).mkv", "Alien (1979).nfo", "poster.jpg"]) is None


def test_stack_and_versions_are_not_shared():
    assert _plan(["Alien (1979)-cd1.mkv", "Alien (1979)-cd2.mkv"]) is None
    assert _plan(["Alien (1979) - 1080p.mkv", "Alien (1979) - 4K.mkv"], folder="Alien (1979)") is None


def test_trailer_and_sample_do_not_make_a_shared_folder():
    assert _plan(["Alien (1979).mkv", "Alien (1979)-trailer.mkv", "sample.mkv"],
                 {"Alien (1979)-trailer.mkv": 1 << 20, "sample.mkv": 1 << 20}) is None


def test_two_movies_each_own_their_files():
    names = ["Movie A (2001).mkv", "Movie A (2001).nfo", "Movie A (2001)-poster.jpg", "Movie A (2001).en.srt",
             "Movie B (2002).mkv", "poster.jpg", "movie.nfo", "folder.jpg", "notes.txt"]
    p = _plan(names)
    assert [u["item"] for u in p["units"]] == ["Movie A (2001).mkv", "Movie B (2002).mkv"]
    a, b = p["units"]
    assert sorted(a["files"]) == sorted(["Movie A (2001).mkv", "Movie A (2001).nfo", "Movie A (2001)-poster.jpg",
                                         "Movie A (2001).en.srt"])
    assert b["files"] == ["Movie B (2002).mkv"]
    assert sorted(p["orphans"]) == sorted(["poster.jpg", "movie.nfo", "folder.jpg", "notes.txt"])
    assert sorted(p["folder_meta"]) == sorted(["poster.jpg", "movie.nfo", "folder.jpg"])


def test_a_stack_inside_a_shared_folder_is_one_movie():
    names = ["Movie A (2001).mkv", "Movie C (2003)-cd1.mkv", "Movie C (2003)-cd2.mkv", "Movie C (2003).nfo",
             "Movie C (2003)-poster.jpg", "Movie C (2003)-cd1.nfo"]
    p = _plan(names)
    assert [u["item"] for u in p["units"]] == ["Movie A (2001).mkv", "Movie C (2003)-cd1.mkv"]
    c = p["units"][1]
    assert c["stem"] == "Movie C (2003)"
    assert c["videos"] == ["Movie C (2003)-cd1.mkv", "Movie C (2003)-cd2.mkv"]
    assert sorted(c["files"]) == sorted(names[1:])


def test_longest_name_wins():
    names = ["Movie (2001).mkv", "Movie (2001).Extended.mkv", "Movie (2001).Extended.nfo", "Movie (2001).nfo",
             "Movie (2001).pt.srt"]
    p = _plan(names)
    by = {u["item"]: sorted(u["files"]) for u in p["units"]}
    assert by["Movie (2001).Extended.mkv"] == ["Movie (2001).Extended.mkv", "Movie (2001).Extended.nfo"]
    assert by["Movie (2001).mkv"] == ["Movie (2001).mkv", "Movie (2001).nfo", "Movie (2001).pt.srt"]


def test_a_name_that_only_starts_alike_is_not_owned():
    names = ["Up (2009).mkv", "Upgrade (2018).mkv", "Upgrade (2018).nfo"]
    p = _plan(names)
    by = {u["item"]: u["files"] for u in p["units"]}
    assert by["Up (2009).mkv"] == ["Up (2009).mkv"]
    assert sorted(by["Upgrade (2018).mkv"]) == ["Upgrade (2018).mkv", "Upgrade (2018).nfo"]


def test_trailer_follows_its_movie():
    names = ["Movie A (2001).mkv", "Movie A (2001)-trailer.mkv", "Movie B (2002).mkv"]
    p = _plan(names, {"Movie A (2001)-trailer.mkv": 1 << 20})
    a = p["units"][0]
    assert a["videos"] == ["Movie A (2001).mkv"]
    assert "Movie A (2001)-trailer.mkv" in a["files"]


def test_four_movies():
    names = [f"Movie {c} (200{i}).mkv" for i, c in enumerate("ABCD")]
    assert len(_plan(names)["units"]) == 4


def test_item_key():
    assert sf.item_key("z:\\filmes\\shared", None) == "z:\\filmes\\shared"
    assert sf.item_key("z:\\filmes\\shared", "") == "z:\\filmes\\shared"
    k = sf.item_key("z:\\filmes\\shared", "Movie A.mkv")
    assert k == "z:\\filmes\\shared|movie a.mkv"
    assert sf.folder_of_key(k) == "z:\\filmes\\shared"
