# =============================================================================
# shared_folder.py
# Metadata & MediaClinic — several movies in one folder ("shared folder")      ### NEW v0.20.3 F6 ###
# Author:  Luiz Junqueira & Claude AI
#
# A folder whose videos are two or more movies (not the parts of one stack, not versions of one movie) is a
# "shared folder". Each movie in it gets its own table row. A movie owns the files whose names start with its
# video name (or, for a stack, its stack name) followed by "." or "-": "<video>.nfo", "<video>-poster.jpg",
# "<video>.en.srt", "<video>-trailer.mkv" — the per-file names Kodi reads. Files that start with no movie's
# name ("movie.nfo", "poster.jpg", "folder.jpg", "fanart.jpg", "movie.xml" …) belong to no movie
# (the user's decision Q3, 2026-12-01).
#
# The item key of a row is the folder key for a movie in its own folder (unchanged) and "<folder key>|<video>"
# for a movie in a shared folder; TV episodes (F2) can reuse it. Kind-neutral (SR3). No I/O, no Tk.
# =============================================================================
from __future__ import annotations

import os
from typing import Iterable, Optional

import naming_catalog as _nc

SEPS = (".", "-")                                   # what follows a movie's name in the names of its files
META_EXTS = (".nfo", ".xml") + tuple(_nc.ART_EXTS)  # folder-level metadata a shared folder should not hold
KEY_SEP = "|"


def _stem(name: str) -> str:
    return _nc._stem(name)


def _owner_prefixes(units: list) -> list:
    """(prefix lower, unit index), longest first."""
    out = []
    for i, u in enumerate(units):
        for p in {u["stem"]} | {_stem(v) for v in u["videos"]}:
            if p:
                out.append((p.lower(), i))
    out.sort(key=lambda t: len(t[0]), reverse=True)
    return out


def owner(name: str, prefixes: list) -> Optional[int]:
    """The unit index the file *name* belongs to (the longest movie name it starts with, followed by "." or
    "-"), or None."""
    low = name.lower()
    for p, i in prefixes:
        if len(low) > len(p) and low.startswith(p) and low[len(p)] in SEPS:
            return i
    return None


def plan(names: Iterable[str], videos: Iterable[tuple], folder_name: str = "") -> Optional[dict]:
    """None when the folder holds one movie (or a stack / versions of one movie, or only extras).

    Else {"units": [{"item": the movie's main video, "stem": the name its files start with, "videos": [its
    video files], "files": [every file it owns]}] (sorted by item), "orphans": [files of no movie],
    "folder_meta": [orphans that are NFO / XML / images]}.
    names: every file name of the folder; videos: [(name, size)]."""
    videos = [(n, s) for n, s in videos]
    if len(videos) < 2:
        return None
    g = _nc.group_videos(videos, folder_name)
    if g["group"] or g["n_main"] < 2:
        return None
    kinds = g["kinds"]
    mains = sorted((v for v in videos if v[0] not in kinds), key=lambda v: v[0].lower())
    by_base = {}
    for n, s in mains:
        sb = _nc.stack_base(_stem(n))
        by_base.setdefault(sb[0] if sb else "\0" + _stem(n).lower(), []).append((n, s, sb))
    units = []
    for base, vids in by_base.items():
        if len(vids) >= 2 and not base.startswith("\0"):          # a stack: part 1 is the item, Kodi's stack name the stem
            vids.sort(key=lambda t: t[2][1])
            units.append({"item": vids[0][0], "stem": _nc.stack_title(_stem(vids[0][0])) or _stem(vids[0][0]),
                          "videos": [v[0] for v in vids]})
        else:
            for n, _s, _sb in vids:
                units.append({"item": n, "stem": _stem(n), "videos": [n]})
    if len(units) < 2:
        return None
    units.sort(key=lambda u: u["item"].lower())
    prefixes = _owner_prefixes(units)
    for u in units:
        u["files"] = list(u["videos"])
    orphans = []
    for n in sorted(names, key=str.lower):
        if any(n in u["videos"] for u in units):
            continue
        i = owner(n, prefixes)
        if i is None:
            orphans.append(n)
        else:
            units[i]["files"].append(n)
    meta = [n for n in orphans if os.path.splitext(n)[1].lower() in META_EXTS]
    return {"units": units, "orphans": orphans, "folder_meta": meta}


def item_key(folder_key: str, item: Optional[str]) -> str:
    """The row's item key: the folder key, plus "|<video>" for a movie in a shared folder."""
    return f"{folder_key}{KEY_SEP}{item.lower()}" if item else folder_key


def folder_of_key(key: str) -> str:
    """The folder key inside an item key."""
    return key.split(KEY_SEP, 1)[0]
