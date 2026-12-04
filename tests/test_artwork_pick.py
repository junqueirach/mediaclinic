"""Pure tests for artwork_pick.py (v0.20.3 FP2 / FP3)."""
import os

import artwork_pick as ap

D = os.path.join("lib", "Movie (2001)")
P = os.path.join(D, "poster.jpg")
KP = os.path.join(D, "Movie (2001)-poster.jpg")
F = os.path.join(D, "folder.jpg")
OLD_FP = os.path.join(D, "folder.png")


def test_split_targets_keeps_order():
    assert ap.split_targets([P, KP, F]) == ([P, KP], [F])
    assert ap.split_targets([P]) == ([P], [])


def test_initial_save_as_table():
    # the tester's case: poster present, folder.jpg missing, opened from that warning
    assert ap.initial_save_as(ap.ORIGIN_FOLDER_MISSING, True, False, True) == ap.SAVE_FOLDER
    assert ap.initial_save_as(ap.ORIGIN_POSTER_MISSING, False, True, True) == ap.SAVE_POSTER
    assert ap.initial_save_as(ap.ORIGIN_POSTER_MISSING, False, False, True) == ap.SAVE_BOTH
    assert ap.initial_save_as(ap.ORIGIN_FOLDER_MISSING, True, False, True, poster_bad=True) == ap.SAVE_BOTH
    assert ap.initial_save_as(ap.ORIGIN_MENU, True, True, True) == ap.SAVE_BOTH
    assert ap.initial_save_as(ap.ORIGIN_MENU, True, True, True, folder_differs_on_purpose=True) == ap.SAVE_POSTER
    assert ap.initial_save_as(ap.ORIGIN_FOLDER_MISSING, True, False, False) == ap.SAVE_POSTER   # Infuse alone
    # Kodi naming with "folder.jpg optional": the menu starts on Poster only (no new folder.jpg, as before)
    assert ap.initial_save_as(ap.ORIGIN_MENU, True, False, True, folder_by_default=False) == ap.SAVE_POSTER
    assert ap.initial_save_as(ap.ORIGIN_FOLDER_MISSING, True, False, True, folder_by_default=False) == ap.SAVE_FOLDER
    # Fix Image → Find online for folder.jpg: folder.jpg only, also with a bad poster
    assert ap.initial_save_as(ap.ORIGIN_FOLDER, True, True, True, poster_bad=True) == ap.SAVE_FOLDER


def test_targets_for_each_choice():
    assert ap.targets_for(ap.SAVE_FOLDER, [P], [F]) == [F]
    assert ap.targets_for(ap.SAVE_POSTER, [P, KP], [F]) == [P, KP]
    assert ap.targets_for(ap.SAVE_BOTH, [P], [F]) == [P, F]
    # Kodi naming with "folder.jpg optional": no folder target by default, the user's choice still writes it
    assert ap.targets_for(ap.SAVE_FOLDER, [KP], [], folder_fallback=F) == [F]
    assert ap.targets_for(ap.SAVE_BOTH, [KP], [], folder_fallback=F) == [KP, F]
    assert ap.targets_for(ap.SAVE_FOLDER, [KP], []) == []


def test_removals_only_for_written_names():
    assert ap.removals_for([F], [OLD_FP]) == [OLD_FP]
    assert ap.removals_for([P], [OLD_FP]) == []


def test_not_changed_names():
    assert ap.not_changed(ap.SAVE_FOLDER, [P], [F]) == ["poster.jpg"]
    assert ap.not_changed(ap.SAVE_BOTH, [P], [F]) == []


def test_caption_and_now():
    assert ap.caption_lines(2, "TMDB", "2000×3000 (2:3)  1.3 MB  · en") == ("#2  2000×3000 (2:3)  1.3 MB", "TMDB · en")
    assert ap.caption_lines(2, "TMDB", "2000×3000 (2:3)  · en", "Now") == ("#2  2000×3000 (2:3)  · Now", "TMDB · en")
    assert ap.caption_lines(1, "Frame", "1920×1080 at 0:12:00") == ("#1  1920×1080 at 0:12:00", "Frame")
    assert ap.same_as_now(2000, 3000, 2000, 3000)
    assert not ap.same_as_now(2000, 3000, 1000, 1500)
    assert not ap.same_as_now(0, 0, 0, 0)


def test_save_label_keys():
    assert {ap.save_label_key(c) for c in ap.SAVE_CHOICES} == {"fp.save_folder", "fp.save_poster", "fp.save_both"}
