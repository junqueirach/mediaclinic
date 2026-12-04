# =============================================================================
# nfo_extra.py
# Metadata & MediaClinic — NFO files an item does not need (pure)          ### NEW v0.20.3 NF1 ###
# Author:  Luiz Junqueira & Claude AI
#
# Two cases (a tester report): several NFOs a program reads (movie.nfo AND <video>.nfo: one is used, the other is
# a trap when the two differ), and NFOs NO program reads (a release group's "Movie.2001.1080p-GRP.nfo"). The caller
# lists the folder (names, paths, sizes) and says which NFOs the programs read, in their reading order; this module
# says which files a fix deletes. Kind-neutral (SR3): F6 passes one movie file's NFOs, F2 an episode's.
# =============================================================================
from __future__ import annotations

from typing import Sequence

KEEP_ALWAYS = frozenset({"set.nfo", "tvshow.nfo", "season.nfo"})   # collection / series files are never "stray"


def stray(all_nfos: Sequence[str], readable: Sequence[str]) -> list[str]:
    """The .nfo names no program reads: not in *readable* (the reading order of resolve_nfo), not a collection /
    series file — and none when the folder holds ONE .nfo (Kodi then reads it whatever its name)."""
    nfos = [n for n in all_nfos if n.lower().endswith(".nfo")]
    if len(nfos) <= 1:
        return []
    read = {n.lower() for n in readable}
    return sorted((n for n in nfos if n.lower() not in read and n.lower() not in KEEP_ALWAYS), key=str.lower)


def plan(which: str, readable: Sequence[tuple[str, str]], strays: Sequence[tuple[str, str]],
         sizes: dict | None = None) -> dict:
    """What the fix does for one item.

    which    : "multi" (keep the NFO in use, delete the other readable ones) or "stray" (delete the unread ones)
    readable : [(name, path)] in reading order (the first one is the NFO in use)
    strays   : [(name, path)] of the NFOs no program reads
    Returns {"keep": name | None, "delete": [(name, path, size)]}."""
    sizes = sizes or {}
    if which == "multi":
        keep = readable[0][0] if readable else None
        dele = list(readable[1:])
    elif which == "stray":
        keep = readable[0][0] if readable else None
        dele = list(strays)
    else:
        raise ValueError(f"unknown NFO fix: {which!r}")
    return {"keep": keep, "delete": [(n, p, int(sizes.get(p, 0) or 0)) for n, p in dele]}
