# =============================================================================
# discard_folder.py
# Metadata & MediaClinic — "Move to Discard Folder…" (pure planning)          ### NEW v0.20.3 DF1 ###
# Author:  Luiz Junqueira & Claude AI
#
# Nothing is deleted: the chosen item folders are MOVED (a rename on the same drive / share) into
# "<library>\_Discard (MediaClinic)\<their path inside the library>"; the user looks and deletes it in Explorer.
# The discard folder holds the "skip this folder" file of every program (Media Servers Reference, "Skipping a
# folder"), and MediaClinic's scans skip it. Kind-neutral (SR3): it plans moves of folders, whatever they hold.
# No I/O except what the caller passes in (exists / same_drive callbacks), no Tk.
# =============================================================================
from __future__ import annotations

import os
from typing import Callable, Iterable, Optional

DISCARD_NAME = "_Discard (MediaClinic)"

# file name → text. Kodi / Infuse: .nomedia (empty); Jellyfin / Emby: .ignore (EMPTY: Jellyfin 10.11 reads a non-empty
# one as patterns); Plex: .plexignore with a rule for the files and one for the sub-folders (an empty one does nothing)
MARKER_FILES = {".nomedia": "", ".ignore": "", ".plexignore": "*\n*/*\n"}


def discard_root(library: str) -> str:
    """The discard folder of a library."""
    return os.path.join(library, DISCARD_NAME)


def is_discard_path(path: str) -> bool:
    """True for the discard folder itself and anything inside it (scans skip these)."""
    parts = [p.lower() for p in os.path.normpath(path).replace("\\", "/").split("/")]
    return DISCARD_NAME.lower() in parts


def _numbered(path: str, exists: Callable[[str], bool]) -> str:
    """'X' → 'X (2)', 'X (3)' … the first name not taken."""
    if not exists(path):
        return path
    n = 2
    while exists(f"{path} ({n})"):
        n += 1
    return f"{path} ({n})"


def plan_moves(items: Iterable[tuple[str, str]], exists: Callable[[str], bool],
               same_drive: Callable[[str, str], bool]) -> tuple[list[dict], list[tuple[str, str]]]:
    """(moves, refused) for [(item folder, its library)].

    move    = {"src", "dst", "library"}: dst keeps the item's path inside the library (Movies\\A\\Alien →
              _Discard (MediaClinic)\\A\\Alien), a numbered name when taken.
    refused = [(item folder, why)]: why ∈ "not_in_library" (outside its library, or the library itself),
              "already_discarded", "other_drive" (a move would copy: never), "duplicate"."""
    moves, refused, seen, taken = [], [], set(), set()
    for src, lib in items:
        s, l = os.path.normpath(src), os.path.normpath(lib)
        key = os.path.normcase(s)
        if key in seen:
            refused.append((src, "duplicate"))
            continue
        seen.add(key)
        rel = os.path.relpath(s, l) if os.path.normcase(s).startswith(os.path.normcase(l) + os.sep) else None
        if not rel or rel.startswith(".."):
            refused.append((src, "not_in_library"))
            continue
        if is_discard_path(s):
            refused.append((src, "already_discarded"))
            continue
        root = discard_root(l)
        if not same_drive(s, l):
            refused.append((src, "other_drive"))
            continue
        dst = _numbered(os.path.join(root, rel), lambda p: exists(p) or os.path.normcase(p) in taken)
        taken.add(os.path.normcase(dst))
        moves.append({"src": s, "dst": dst, "library": l})
    return moves, refused


def markers_missing(root_files: Iterable[str]) -> list[str]:
    """The marker files the discard folder still lacks (names compared without case)."""
    have = {f.lower() for f in root_files}
    return [n for n in MARKER_FILES if n.lower() not in have]


def size_text(total_bytes: int) -> str:
    """'12.4 GB' — the size the confirmation shows."""
    x = float(total_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if x < 1024 or unit == "TB":
            return f"{x:.0f} {unit}" if unit in ("B", "KB") else f"{x:.1f} {unit}"
        x /= 1024
    return f"{x:.1f} TB"


def roots_used(moves: Iterable[dict]) -> list[str]:
    """The discard folders this run writes into (one per library), in first-use order."""
    out: list[str] = []
    for m in moves:
        r = discard_root(m["library"])
        if r not in out:
            out.append(r)
    return out


def item_back_path(dst: str, library: Optional[str] = None) -> Optional[str]:
    """Where a discarded folder came from (the path inside the discard folder, without a ' (n)' suffix it may have
    got): used by the Undo text only — Undo itself reads the backup manifest's moved_to entries."""
    parts = os.path.normpath(dst).split(os.sep)
    low = [p.lower() for p in parts]
    if DISCARD_NAME.lower() not in low:
        return None
    i = low.index(DISCARD_NAME.lower())
    return os.sep.join(parts[:i] + parts[i + 1:])
