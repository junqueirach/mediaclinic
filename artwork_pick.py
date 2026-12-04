# =============================================================================
# artwork_pick.py
# Metadata & MediaClinic — the Fetch image picker's rules (pure)           ### NEW v0.20.3 FP2 / FP3 ###
# Author:  Luiz Junqueira & Claude AI
#
# What "Save as" offers and starts on in Fetch Poster/Folder, which of the computed targets each choice writes, the
# two-line caption under a thumbnail, and the "Now" tag (an online image the same as the file the item has now).
# Kind-neutral (SR3): it works on target paths and image sizes, never on a movie row. No I/O, no Tk.
# =============================================================================
from __future__ import annotations

import os
from typing import Iterable, Optional, Sequence

SAVE_BOTH = "both"
SAVE_POSTER = "poster"
SAVE_FOLDER = "folder"
SAVE_CHOICES = (SAVE_FOLDER, SAVE_POSTER, SAVE_BOTH)       # the order of the mock-up (folder.jpg only first)

# where the window was opened from (the caller's word for the warning / menu that opened it)
ORIGIN_FOLDER_MISSING = "folder_missing"
ORIGIN_POSTER_MISSING = "poster_missing"
ORIGIN_MENU = "menu"
ORIGIN_FOLDER = "folder"          # the folder image itself (Fix Image → Find online for folder.jpg)


def is_folder_target(path: str) -> bool:
    """True for the folder image (folder.jpg / folder.png): the one target that is not the poster."""
    return os.path.splitext(os.path.basename(path))[0].lower() == "folder"


def split_targets(targets: Sequence[str]) -> tuple[list[str], list[str]]:
    """(poster targets, folder targets) of the list artwork_targets_for_fetch gives, order kept."""
    poster = [t for t in targets if not is_folder_target(t)]
    folder = [t for t in targets if is_folder_target(t)]
    return poster, folder


def initial_save_as(origin: str, poster_exists: bool, folder_exists: bool, folder_offered: bool,
                    folder_differs_on_purpose: bool = False, poster_bad: bool = False,
                    folder_by_default: bool = True) -> str:
    """The choice "Save as" starts on (the mock-up's table).

    origin                    : ORIGIN_FOLDER_MISSING / ORIGIN_POSTER_MISSING / ORIGIN_MENU
    folder_offered            : the folder image is written at all for this item (False: Infuse alone → no choice)
    folder_differs_on_purpose : the rule "Poster and folder image are different" is off and the two differ
    poster_bad                : the poster is corrupt or below the minimum (both are replaced, as before)
    folder_by_default         : the folder image is written today without asking (it exists, plain naming, or the
                                rule "folder.jpg optional with a Kodi poster" is off); False → "both" starts as
                                "Poster only", so a Kodi-named folder never gets a folder.jpg it did not have
    """
    if not folder_offered:
        return SAVE_POSTER
    choice = _initial(origin, poster_exists, folder_exists, folder_differs_on_purpose, poster_bad)
    return SAVE_POSTER if (choice == SAVE_BOTH and not folder_by_default and origin != ORIGIN_FOLDER_MISSING) else choice


def _initial(origin, poster_exists, folder_exists, folder_differs_on_purpose, poster_bad):
    if origin == ORIGIN_FOLDER:
        return SAVE_FOLDER
    if poster_bad:
        return SAVE_BOTH
    if origin == ORIGIN_FOLDER_MISSING and poster_exists and not folder_exists:
        return SAVE_FOLDER
    if origin == ORIGIN_POSTER_MISSING and folder_exists and not poster_exists:
        return SAVE_POSTER
    if origin == ORIGIN_MENU and folder_exists and poster_exists and folder_differs_on_purpose:
        return SAVE_POSTER
    return SAVE_BOTH


def targets_for(choice: str, poster_targets: Sequence[str], folder_targets: Sequence[str],
                folder_fallback: Optional[str] = None) -> list[str]:
    """The files one Save writes, the first one downloaded and the others copied from it.

    folder_fallback: the folder image's path when the item's naming would not write it by default (Kodi naming with
    "folder.jpg optional"): "folder.jpg only" / "both" still write it, because the user asked for it."""
    folder = list(folder_targets) or ([folder_fallback] if folder_fallback else [])
    if choice == SAVE_FOLDER:
        return folder
    if choice == SAVE_POSTER:
        return list(poster_targets)
    return list(poster_targets) + folder


def removals_for(written: Iterable[str], to_remove: Iterable[str]) -> list[str]:
    """The stale files (an old folder.png next to the new folder.jpg …) that go only when their replacement is
    among the files this Save writes: a "Poster only" save never removes the old folder image."""
    stems = {os.path.normcase(os.path.splitext(w)[0]) for w in written}
    return [r for r in to_remove if os.path.normcase(os.path.splitext(r)[0]) in stems]


def not_changed(choice: str, poster_targets: Sequence[str], folder_targets: Sequence[str],
                folder_fallback: Optional[str] = None) -> list[str]:
    """Names of the files that exist as targets but this Save leaves alone (for "… was not changed")."""
    written = {os.path.normcase(t) for t in targets_for(choice, poster_targets, folder_targets, folder_fallback)}
    every = list(poster_targets) + (list(folder_targets) or ([folder_fallback] if folder_fallback else []))
    return [os.path.basename(t) for t in every if os.path.normcase(t) not in written]


def caption_lines(rank: int, badge: str, detail: str, now_label: str = "") -> tuple[str, str]:
    """The two caption lines under a thumbnail (FP3: 9-10 pt instead of one 7-pt line):
    '#2  2000×3000 (2:3)  1.3 MB  · Now' and 'TMDB · en'. *detail* is image_entry_text's second part (the size first,
    then "  · " and the language); *now_label* is the translated "Now" tag, or "" when the image is not the current one."""
    size, _sep, rest = (detail or "").partition("  · ")
    first = f"#{rank}  {size.strip()}" + (f"  · {now_label}" if now_label else "")
    second = " · ".join(x for x in (badge, rest.strip()) if x)
    return first, second


def same_as_now(img_w: int, img_h: int, now_w: int, now_h: int) -> bool:
    """The "Now" tag: the online image has exactly the size of the file the item has now (the mock-up's rule)."""
    return bool(img_w and img_h and now_w and now_h) and (img_w, img_h) == (now_w, now_h)


def save_label_key(choice: str) -> str:
    """The i18n key of the Save button's text for a choice ('Save #{n} as folder.jpg' …)."""
    return {SAVE_FOLDER: "fp.save_folder", SAVE_POSTER: "fp.save_poster", SAVE_BOTH: "fp.save_both"}.get(
        choice, "fp.save_both")
