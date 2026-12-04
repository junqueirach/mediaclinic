# =============================================================================
# settings_test_harness.py
# Metadata & MediaClinic — Settings Subsystem Test Harness
# Version: 0.19.2  (12 tabs; T09 pumps a real mainloop; T13–T15 added in v0.19.1 I9, T16 in B24, T18 in v0.19.2 B28)
# Author:  Luiz Junqueira & Claude AI
#
# PURPOSE
# -------
# Verifies the settings subsystem works correctly without requiring a real
# media library or user interaction.  Runs headlessly using a hidden Tk root.
#
# WHAT IS TESTED
# --------------
#   1. SettingsContext can be instantiated with fake callables
#   2. Fake settings load and are well-formed
#   3. SettingsDialog opens without exception
#   4. All 11 tabs build without exception
#   5. Snapshot is taken on open (structured shape)
#   6. Simulated Save writes expected values into the settings dict
#   7. _rescan_changed() returns False (no changes) after a neutral save
#   8. _rescan_changed() returns True when a relevant setting is changed
#   9. Browser-only change does NOT set changed["any"] = True
#  10. No UI freeze: dialog opens, saves, and closes within 3 seconds
#  11. run_async delivers callback on main thread without deadlock
#  13. Image Sizes ↔ Health Rules quality combos mirror both ways   (v0.19.1)
#  14. The v0.19.0/v0.19.1 health-rule rows exist and save          (v0.19.1)
#  15. The window-memory hook is called by the dialog               (v0.19.1)
#  17. fanart.tv key block: link, save, key-only change = no rescan (v0.19.1 I10)
#
# RUN
# ---
#   python settings_test_harness.py
#
# Exit code 0 = all tests passed.
# =============================================================================

import copy          # v0.19.4 B97 — deep copies of DEFAULT_SETTINGS
import json          # v0.19.4 B97 — T34 writes a settings.json
import os            # v0.19.2 B28 — T18 reads the schema next to this file
import tempfile      # v0.19.4 B97 — T34
import sys
import threading
import time
import tkinter as tk
import traceback
import logging

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("TestHarness")

os.environ["MEDIACLINIC_TEST_DEFAULTS"] = "1"     # v0.20.0 HP1d: today's rule defaults, not the Tight preset of a first start

# ### NEW v0.20.3 ST1 ### every temp folder of the harness goes into ONE folder, removed at exit (read-only files too);
# MEDIACLINIC_SELFTEST_KEEP=1 keeps it. Before, each run left an hn_sets_* folder in %TEMP%.
import atexit as _atexit_st1, shutil as _shutil_st1, stat as _stat_st1
_HN_TMP = tempfile.mkdtemp(prefix="mediaclinic_harness_")
tempfile.tempdir = _HN_TMP


def _hn_cleanup(path=_HN_TMP):
    if os.environ.get("MEDIACLINIC_SELFTEST_KEEP") == "1":
        print(f"ST1: temp folder kept: {path}")
        return

    def _force(func, p, _exc):
        try:
            os.chmod(p, _stat_st1.S_IWRITE)
            func(p)
        except OSError:
            pass
    for _i in range(5):
        try:
            if sys.version_info >= (3, 12):
                _shutil_st1.rmtree(path, onexc=_force)
            else:
                _shutil_st1.rmtree(path, onerror=_force)
        except OSError:
            pass
        if not os.path.exists(path):
            return
        time.sleep(0.3)
    print(f"ST1: the harness temp folder could not be removed completely: {path}")


_atexit_st1.register(_hn_cleanup)

# ── Import subsystem ──────────────────────────────────────────────────────────
from settings_model import (
    DEFAULT_SETTINGS, DEFAULT_TAG_PAIRS, WORLD_LANGUAGES,
    POSTER_QUALITY_TIERS, FANART_QUALITY_TIERS,
)
from settings_context import SettingsContext, run_async
from settings_dialog import SettingsDialog, _inject_globals

# ══════════════════════════════════════════════════════════════════════════════
# Fake implementations
# ══════════════════════════════════════════════════════════════════════════════

def _fake_find_ffmpeg(custom_dir=""):
    return ("/fake/ffmpeg", "/fake/ffprobe")

def _fake_test_ffmpeg(ff, fp):
    return True, True, "OK", "OK"

def _fake_find_notepadpp():
    return None

def _fake_save_settings(s):
    pass  # no-op

def _fake_refresh_ffmpeg():
    pass  # no-op

def _fake_detect_browsers():
    return [("Fake Browser", "/fake/browser.exe")]

def _fake_open_url(url):
    pass

def _fake_clean_backup(active_folder=None):
    pass

# ── Build fake settings ───────────────────────────────────────────────────────
def _make_fake_settings():
    s = copy.deepcopy(DEFAULT_SETTINGS)       ### MODIFIED v0.19.4 B97 — was dict(): a shallow copy shared the sub-dicts ###
    s["text_editor"]   = ""
    s["ffmpeg_path"]   = ""
    s["lang_ok_code"]  = "PT"
    s["genre_list"]    = "Action\nComedy\nDrama"
    s["tag_pairs"]     = None
    return s

# ══════════════════════════════════════════════════════════════════════════════
# Test runner
# ══════════════════════════════════════════════════════════════════════════════

_PASS = []
_FAIL = []

def _check(name, condition, detail=""):
    if condition:
        _PASS.append(name)
        print(f"  [PASS] {name}")
    else:
        _FAIL.append(name)
        print(f"  [FAIL] {name}" + (f": {detail}" if detail else ""))


def run_all():
    root = tk.Tk()
    root.withdraw()

    fake_settings = _make_fake_settings()

    # ── Test 1: SettingsContext instantiation ─────────────────────────────────
    try:
        ctx = SettingsContext(
            app_name             = "TestApp",
            settings             = fake_settings,
            defaults             = copy.deepcopy(DEFAULT_SETTINGS),   ### v0.19.4 B97 ###
            tag_pairs            = list(DEFAULT_TAG_PAIRS),
            world_languages      = list(WORLD_LANGUAGES),
            logger               = logger,
            ffmpeg_finder        = _fake_find_ffmpeg,
            notepadpp_finder     = _fake_find_notepadpp,
            ffmpeg_tester        = _fake_test_ffmpeg,
            save_settings        = _fake_save_settings,
            refresh_ffmpeg       = _fake_refresh_ffmpeg,
            detect_browsers      = _fake_detect_browsers,
            open_url             = _fake_open_url,
            poster_quality_tiers = list(POSTER_QUALITY_TIERS),
            fanart_quality_tiers = list(FANART_QUALITY_TIERS),
            clean_backup         = _fake_clean_backup,
            backup_root          = "/fake/backup",
        )
        _check("T01 SettingsContext instantiation", True)
    except Exception as e:
        _check("T01 SettingsContext instantiation", False, str(e))
        root.destroy()
        return

    # ── Test 2: _inject_globals shim ─────────────────────────────────────────
    try:
        _inject_globals(
            app_name           = "TestApp",
            settings           = fake_settings,
            default_settings   = copy.deepcopy(DEFAULT_SETTINGS),   ### v0.19.4 B97 ###
            default_tag_pairs  = list(DEFAULT_TAG_PAIRS),
            world_languages    = list(WORLD_LANGUAGES),
            logger             = logger,
            fn_find_ffmpeg     = _fake_find_ffmpeg,
            fn_find_notepadpp  = _fake_find_notepadpp,
            fn_test_ffmpeg     = _fake_test_ffmpeg,
            fn_save_settings   = _fake_save_settings,
            fn_refresh_ffmpeg  = _fake_refresh_ffmpeg,
            fn_detect_browsers = _fake_detect_browsers,
            fn_open_url        = _fake_open_url,
            poster_quality_tiers = list(POSTER_QUALITY_TIERS),
            fanart_quality_tiers = list(FANART_QUALITY_TIERS),
            fn_clean_backup    = _fake_clean_backup,
            backup_root        = "/fake/backup",
        )
        _check("T02 _inject_globals shim (no exception)", True)
    except Exception as e:
        _check("T02 _inject_globals shim (no exception)", False, str(e))

    # ── Test 3: Dialog opens without exception ────────────────────────────────
    dlg = None
    try:
        dlg = SettingsDialog(root, tab=0, ctx=ctx)
        _check("T03 SettingsDialog opens", True)
    except Exception as e:
        _check("T03 SettingsDialog opens", False, str(e))
        root.destroy()
        return

    # Process pending events so all tabs build fully
    root.update()

    # ── Test 4: All 12 tabs exist ─────────────────────────────────────────────  ### MODIFIED_BY_CLAUDE_v18.2 ###
    try:
        tab_count = len(dlg._nb.tabs())
        _check("T04 All 12 tabs built", tab_count == 12,                         ### MODIFIED_BY_CLAUDE_v18.2 ###
               f"got {tab_count}")
    except Exception as e:
        _check("T04 All 10 tabs built", False, str(e))

    # ── Test 5: Snapshot is structured ───────────────────────────────────────
    try:
        snap = dlg._rescan_snapshot
        has_image_sizes = isinstance(snap.get("image_sizes"), dict)
        has_language    = isinstance(snap.get("language"), str)
        has_genres      = isinstance(snap.get("genres"), list)
        has_tag_pairs   = isinstance(snap.get("tag_pairs"), list)
        ok = has_image_sizes and has_language and has_genres and has_tag_pairs
        _check("T05 Snapshot is structured (4 typed sub-keys)", ok,
               f"image_sizes={has_image_sizes} language={has_language} "
               f"genres={has_genres} tag_pairs={has_tag_pairs}")
    except Exception as e:
        _check("T05 Snapshot is structured", False, str(e))

    # ── Test 6: _rescan_changed returns False with no changes ─────────────────
    try:
        changed = dlg._rescan_changed()
        _check("T06 No changes → changed['any'] is False",
               changed["any"] is False,
               f"got {changed}")
    except Exception as e:
        _check("T06 No changes → changed['any'] is False", False, str(e))

    # ── Test 7: Language change triggers rescan ───────────────────────────────
    try:
        original_lang = dlg._lang_var.get()
        new_lang = "DE" if original_lang != "DE" else "FR"
        dlg._lang_var.set(new_lang)
        changed = dlg._rescan_changed()
        dlg._lang_var.set(original_lang)   # restore
        _check("T07 Language change → changed['language'] is True",
               changed["language"] is True and changed["any"] is True,
               f"got {changed}")
    except Exception as e:
        _check("T07 Language change → changed['language'] is True", False, str(e))

    # ── Test 8: Browser-only change does NOT trigger rescan ──────────────────
    try:
        original_browser = dlg._browser_var.get()
        dlg._browser_var.set("/some/new/browser.exe")
        changed = dlg._rescan_changed()
        dlg._browser_var.set(original_browser)
        _check("T08 Browser change → changed['any'] is False",
               changed["any"] is False,
               f"got {changed}")
    except Exception as e:
        _check("T08 Browser change → changed['any'] is False", False, str(e))

    # ── Test 9: run_async delivers callback on main thread ────────────────────
    _async_result = []
    _async_done   = threading.Event()

    def _fake_work():
        time.sleep(0.05)
        return 42

    def _fake_callback(val):
        _async_result.append(val)
        _async_done.set()

    try:
        run_async(_fake_work, callback=_fake_callback, root=root)
        # v0.19.0: worker threads may only call root.after() while the main
        # thread is inside mainloop() (tkinter raises "main thread is not in
        # main loop" otherwise), so pump a real mainloop for up to 2 s.
        def _poll():
            if _async_done.is_set() or time.time() > _deadline:
                root.quit()
            else:
                root.after(10, _poll)
        _deadline = time.time() + 2.0
        root.after(10, _poll)
        root.mainloop()
        _check("T09 run_async delivers callback with correct value",
               _async_result == [42],
               f"got {_async_result}")
    except Exception as e:
        _check("T09 run_async delivers callback", False, str(e))

    # ── Test 10: run_async raises ValueError without root ────────────────────
    try:
        raised = False
        try:
            run_async(lambda: None, callback=lambda x: x, root=None)
        except ValueError:
            raised = True
        _check("T10 run_async(callback=…, root=None) raises ValueError", raised)
    except Exception as e:
        _check("T10 run_async ValueError guard", False, str(e))

    # ── Test 11: Simulated Save — no exception, settings written ─────────────
    try:
        save_ok = True
        try:
            dlg._lang_var.set("DE")
            dlg._save_close()
            root.update()
        except Exception as ex:
            save_ok = False
            traceback.print_exc()
        lang_written = (fake_settings.get("lang_ok_code") == "DE")
        _check("T11 Simulated Save — no exception, lang written to settings",
               save_ok and lang_written,
               f"save_ok={save_ok} lang_in_settings={fake_settings.get('lang_ok_code')}")
    except Exception as e:
        _check("T11 Simulated Save", False, str(e))

    # ── Test 12: Dialog is destroyed after Save ───────────────────────────────
    try:
        still_alive = False
        try:
            dlg.winfo_exists()
            still_alive = dlg.winfo_exists()
        except tk.TclError:
            still_alive = False
        _check("T12 Dialog destroyed after Save", not still_alive)
    except Exception as e:
        _check("T12 Dialog destroyed", False, str(e))

    # ── v0.19.1 I9: T13–T15 ──────────────────────────────────────────────────  ### NEW v0.19.1 I9 ###
    # health_rules is a nested dict: give the fake settings their own copy so a
    # save never writes into DEFAULT_SETTINGS.
    fake_settings["health_rules"] = dict(DEFAULT_SETTINGS["health_rules"])

    def _in_loop(fn, seconds=0.6):
        """Run fn inside a real mainloop and keep the loop running briefly, so
        the run_async workers the dialog starts (browser detection …) can
        deliver their callbacks instead of raising "main thread is not in
        main loop"."""
        box = {}
        end = time.time() + seconds
        def _tick():
            if time.time() > end: root.quit()
            else: root.after(20, _tick)
        def _start():
            try: box["r"] = fn()
            except Exception: box["e"] = traceback.format_exc()
            root.after(20, _tick)
        root.after(0, _start); root.mainloop()
        if "e" in box: raise RuntimeError(box["e"])
        return box.get("r")

    # ── Test 13: Image Sizes ↔ Health Rules quality combos are one setting ───
    dlg13 = None
    try:
        dlg13 = _in_loop(lambda: SettingsDialog(root, tab=5, ctx=ctx))
        hr = dlg13._hr_str_vars
        dlg13._fanart_ql_var.set("720p")
        a = hr["fanart_quality_level_minimum"].get() == "720p"
        hr["fanart_quality_level_minimum"].set("540p")
        b = dlg13._fanart_ql_var.get() == "540p"
        hr["poster_folder_quality_level"].set("720p")
        c = dlg13._poster_ql_var.get() == "720p" and dlg13._folder_ql_var.get() == "720p"
        dlg13._poster_ql_var.set("1080p")
        d = hr["poster_folder_quality_level"].get() == "1080p" and dlg13._folder_ql_var.get() == "1080p"
        _check("T13 Image Sizes ↔ Health Rules quality combos mirror both ways",
               a and b and c and d, f"fanart→hr={a} hr→fanart={b} hr→poster+folder={c} poster→hr+folder={d}")
    except Exception as e:
        _check("T13 quality mirror", False, traceback.format_exc())
    finally:
        try:
            if dlg13 is not None and dlg13.winfo_exists():
                dlg13.destroy()
        except tk.TclError:
            pass

    # ── Test 14: the v0.19.0 / v0.19.1 health-rule rows exist and save ───────
    _NEW_RULES = ("image_file_too_small", "image_format_mismatch",          # v0.19.0
                  "genre_only_in_xml", "genre_only_in_nfo", "genre_nfo_wrong_tags",   # v0.19.1
                  "folder_optional_with_kodi_poster", "nfo_name_not_kodi",            # v0.19.1 B23
                  "nfo_unescaped_amp",                                                # v0.19.2 B33
                  "multiple_nfo_files", "poster_missing_with_folder",                 # v0.19.2 F5
                  "id_format_invalid", "year_out_of_range", "numeric_field_invalid",  # v0.19.3 I8
                  "duplicate_single_tag", "empty_required_tag", "unexpected_root",
                  "id_not_kodi", "xml_tags_old_readers",                              # v0.20.0 KR1.1 / KR1.4
                  "nfo_online_art_links", "no_actor_info",                            # v0.20.0 RD9; v0.20.1 AC2 (RD8 removed, EA6)
                  "profile_names_unread",                                             # v0.20.0 F3c
                  "cert_settings",                                                    # v0.20.2 CR
                  "stray_nfo",                                                        # v0.20.3 NF1
                  "shared_folder_files")                                              # v0.20.3 F6
    try:
        dlg14 = _in_loop(lambda: SettingsDialog(root, tab=10, ctx=ctx))
        missing = [k for k in _NEW_RULES if k not in dlg14._hr_vars]
        for k in _NEW_RULES:
            if k in dlg14._hr_vars:
                dlg14._hr_vars[k].set(False)
        dlg14._save_close()
        root.update()
        saved = {k: fake_settings["health_rules"].get(k) for k in _NEW_RULES}
        _check("T14 v0.19 health-rule rows exist and their OFF state is saved",
               not missing and all(v is False for v in saved.values()),
               f"missing={missing} saved={saved}")
    except Exception as e:
        _check("T14 v0.19 health-rule rows", False, traceback.format_exc())

    # ── Test 16: B24 severity combos exist, save, and a change is a rule change ── ### NEW v0.19.1 B24 ###
    try:
        dlg16 = _in_loop(lambda: SettingsDialog(root, tab=10, ctx=ctx))
        hv = dlg16._hr_str_vars
        present = all(k in hv for k in ("single_source_level", "no_source_level"))
        defaults_ok = present and hv["single_source_level"].get() == "error" and hv["no_source_level"].get() == "error"
        hv["single_source_level"].set("warning"); hv["no_source_level"].set("off")
        ch = dlg16._rescan_changed()
        dlg16._save_close(); root.update()
        saved = (fake_settings["health_rules"].get("single_source_level"), fake_settings["health_rules"].get("no_source_level"))
        _check("T16 single-source / no-source severity combos exist, save and count as a rule change",
               present and defaults_ok and saved == ("warning", "off") and ch.get("health_rules") is True,
               f"present={present} defaults_ok={defaults_ok} saved={saved} changed={ch}")
    except Exception as e:
        _check("T16 severity combos", False, traceback.format_exc())

    # ── Test 25: B60 — Repair All's choice when the local title is unclear ───── ### NEW v0.19.3 B60 ###
    try:
        dlg25 = _in_loop(lambda: SettingsDialog(root, tab=10, ctx=ctx))
        hv25 = dlg25._hr_str_vars
        present25 = "title_sync_default" in hv25 and hv25["title_sync_default"].get() == "nfo"
        hv25["title_sync_default"].set("skip")
        dlg25._save_close(); root.update()
        _check("T25 'When Repair All cannot tell the right local title' exists (default: keep the NFO title) and saves",
               present25 and fake_settings["health_rules"].get("title_sync_default") == "skip",
               f"present={present25} saved={fake_settings['health_rules'].get('title_sync_default')}")
    except Exception as e:
        _check("T25 title_sync_default", False, traceback.format_exc())

    # ── Test 49: RD12 — "ID tags written in the NFO" (every tag style / <uniqueid> only) ── ### NEW v0.20.0 RD12 ###
    try:
        dlg49 = _in_loop(lambda: SettingsDialog(root, tab=10, ctx=ctx))
        hv49 = dlg49._hr_str_vars
        present49 = "nfo_id_tags" in hv49 and hv49["nfo_id_tags"].get() in ("all", "kodi")
        hv49["nfo_id_tags"].set("kodi")
        dlg49._save_close(); root.update()
        _check("T49 'ID tags written in the NFO' exists (default: every tag style) and saves '<uniqueid> only'",
               present49 and fake_settings["health_rules"].get("nfo_id_tags") == "kodi",
               f"present={present49} saved={fake_settings['health_rules'].get('nfo_id_tags')}")
        fake_settings["health_rules"]["nfo_id_tags"] = "all"
    except Exception as e:
        _check("T49 nfo_id_tags", False, traceback.format_exc())

    # ── Test 50: F3 — the programs that play the movies (tick boxes) set and save the health mode ── ### NEW v0.20.0 F3a-2 ###
    try:
        _keep50 = (fake_settings.get("health_mode"), fake_settings.get("media_programs"))
        dlg50 = _in_loop(lambda: SettingsDialog(root, tab=10, ctx=ctx))
        none50 = not any(v.get() for v in dlg50._program_vars.values())
        dlg50._program_vars["kodi"].set(True); dlg50._program_vars["mb_mcm"].set(True); dlg50._programs_changed()
        dlg50._save_close(); root.update()
        _check("T50 the program tick boxes start empty; Kodi + MediaBrowser / MCM saves media_programs and health_mode 'nfo_xml'",
               none50 and fake_settings.get("media_programs") == ["kodi", "mb_mcm"] and fake_settings.get("health_mode") == "nfo_xml",
               f"none={none50} saved={fake_settings.get('media_programs')} mode={fake_settings.get('health_mode')}")
        fake_settings["health_mode"], fake_settings["media_programs"] = _keep50[0] or "nfo", _keep50[1] or []
    except Exception as e:
        _check("T50 media_programs", False, traceback.format_exc())

    # ── Test 51: 6h — the Plex NFO tick box: untouched keeps "not asked", untick saves "off" and recomputes health ── ### NEW v0.20.0 6h ###
    try:
        _keep51 = fake_settings.get("plex_nfo_checks")
        fake_settings.pop("plex_nfo_checks", None)
        dlg51 = _in_loop(lambda: SettingsDialog(root, tab=10, ctx=ctx))
        start51 = dlg51._plex_nfo_var.get()
        unchanged51 = dlg51._rescan_changed()["health_rules"]
        dlg51._save_close(); root.update()
        kept51 = fake_settings.get("plex_nfo_checks", "")
        dlg51b = _in_loop(lambda: SettingsDialog(root, tab=10, ctx=ctx))
        dlg51b._plex_nfo_var.set(False)
        changed51 = dlg51b._rescan_changed()["health_rules"]
        dlg51b._save_close(); root.update()
        _check("T51 the Plex NFO tick box starts ticked; Save untouched keeps 'not asked'; unticking counts as a health change and saves 'off'",
               start51 is True and unchanged51 is False and kept51 == "" and changed51 is True
               and fake_settings.get("plex_nfo_checks") == "off",
               f"start={start51} unchanged={unchanged51} kept={kept51!r} changed={changed51} saved={fake_settings.get('plex_nfo_checks')!r}")
        if _keep51 is None:
            fake_settings.pop("plex_nfo_checks", None)
        else:
            fake_settings["plex_nfo_checks"] = _keep51
    except Exception as e:
        _check("T51 plex_nfo_checks", False, traceback.format_exc())

    # ── Test 26: B63 — sort_spec / sort_presets survive Save & Apply ─────────── ### NEW v0.19.3 B63 ###
    try:
        fake_settings["sort_spec"] = [{"key": "rating", "dir": "high"}, {"key": "year", "dir": "newest"}]
        fake_settings["sort_presets"] = [{"name": "Mine", "levels": [{"key": "library", "dir": "asc"}]}]
        dlg26 = _in_loop(lambda: SettingsDialog(root, tab=9, ctx=ctx))
        dlg26._save_close(); root.update()
        _check("T26 sort_spec and sort_presets are kept by Save & Apply (no widget, not reset)",
               fake_settings.get("sort_spec") == [{"key": "rating", "dir": "high"}, {"key": "year", "dir": "newest"}]
               and fake_settings.get("sort_presets") == [{"name": "Mine", "levels": [{"key": "library", "dir": "asc"}]}],
               f"{fake_settings.get('sort_spec')} {fake_settings.get('sort_presets')}")
    except Exception as e:
        _check("T26 sort settings", False, traceback.format_exc())

    # ── Test 27: I12 — "Delete the oldest backups automatically" ─────────────── ### NEW v0.19.3 I12 ###
    try:
        dlg27 = _in_loop(lambda: SettingsDialog(root, tab=11, ctx=ctx))
        ok27 = hasattr(dlg27, "_backup_cleanup_var") and dlg27._backup_cleanup_var.get() is True
        dlg27._backup_cleanup_var.set(False)
        dlg27._save_close(); root.update()
        _check("T27 Backup tab: 'Delete the oldest backups automatically' (default ON) exists and saves",
               ok27 and fake_settings.get("backup_cleanup_enabled") is False, f"ok={ok27} saved={fake_settings.get('backup_cleanup_enabled')}")
        fake_settings["backup_cleanup_enabled"] = True
    except Exception as e:
        _check("T27 backup_cleanup_enabled", False, traceback.format_exc())

    # ── Test 15: the window-memory hook is called by the dialog ──────────────
    _hook_calls = []
    def _spy_hook(win, win_id, resizable):
        _hook_calls.append((win, win_id, resizable))
    try:
        SettingsDialog._remember_window_hook = staticmethod(_spy_hook)
        dlg15 = _in_loop(lambda: SettingsDialog(root, tab=0, ctx=ctx))
        _check("T15 window-memory hook called once with (dialog, 'SettingsDialog', True)",
               len(_hook_calls) == 1 and _hook_calls[0][0] is dlg15
               and _hook_calls[0][1:] == ("SettingsDialog", True),
               f"calls={[(c[1], c[2]) for c in _hook_calls]}")
        dlg15.destroy()
    except Exception as e:
        _check("T15 window-memory hook", False, traceback.format_exc())
    finally:
        try:
            del SettingsDialog._remember_window_hook
        except AttributeError:
            pass

    # ── Test 17: fanart.tv key block (v0.19.1 I10) ────────────────────────────   ### NEW v0.19.1 I10 ###
    _opened = []
    try:
        dlg17 = _in_loop(lambda: SettingsDialog(root, tab=1, ctx=ctx))
        dlg17._open_url_fn = _opened.append
        has_block = all(hasattr(dlg17, a) for a in ("_fanarttv_var", "_fanarttv_client_var", "_fanarttv_entry",
                                                     "_fanarttv_client_entry", "_fanarttv_status", "_fanarttv_link"))
        masked = has_block and dlg17._fanarttv_entry.cget("show") == "•" and dlg17._fanarttv_client_entry.cget("show") == "•"
        link_ok = has_block and "fanart.tv" in dlg17._fanarttv_link.cget("text")
        if has_block:
            # ### MODIFIED v0.19.5 I22 ### run the label's real binding: event_generate is lost while the dialog is not yet on screen
            import re as _re17
            _lk17 = dlg17._fanarttv_link
            _lk17.tk.eval(_re17.sub(r"%(.)", lambda m: str(_lk17) if m.group(1) == "W" else "0", str(_lk17.bind("<Button-1>"))))
            root.update()
        _check("T17a fanart.tv block exists (masked key + client key) and its link opens the key page",
               has_block and masked and link_ok and _opened == ["https://fanart.tv/get-an-api-key/"],
               f"block={has_block} masked={masked} link={link_ok} opened={_opened}")
        dlg17._fanarttv_var.set("FAKEKEY123"); dlg17._fanarttv_client_var.set("VIPKEY456")
        ch = dlg17._rescan_changed()
        dlg17._save_close(); root.update()
        _check("T17b a key-only change → changed['any'] is False",
               ch["any"] is False, f"got {ch}")
        _check("T17c Save & Apply writes both fanart.tv keys",
               fake_settings.get("fanarttv_api_key") == "FAKEKEY123" and fake_settings.get("fanarttv_client_key") == "VIPKEY456",
               f"api={fake_settings.get('fanarttv_api_key')!r} client={fake_settings.get('fanarttv_client_key')!r}")
    except Exception as e:
        _check("T17 fanart.tv key block", False, traceback.format_exc())

    # ── Test 18: FFmpeg limits for "Frames from movie" (v0.19.2 B28) ─────────   ### NEW v0.19.2 B28 ###
    try:
        import json as _json18
        _schema18 = _json18.load(open(next(q for q in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings_schema.json"),
                                        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "settings_schema.json"))
                                  if os.path.isfile(q)),
                                      encoding="utf-8"))["properties"]
        _check("T18a new keys in DEFAULT_SETTINGS and the schema (20 s / 180 s)",
               DEFAULT_SETTINGS.get("ffmpeg_frame_timeout_sec") == 20 and DEFAULT_SETTINGS.get("ffmpeg_run_budget_sec") == 180
               and _schema18["ffmpeg_frame_timeout_sec"]["default"] == 20 and _schema18["ffmpeg_run_budget_sec"]["default"] == 180,
               f"defaults={DEFAULT_SETTINGS.get('ffmpeg_frame_timeout_sec')}/{DEFAULT_SETTINGS.get('ffmpeg_run_budget_sec')}")
        dlg18 = _in_loop(lambda: SettingsDialog(root, tab=0, ctx=ctx))
        has18 = hasattr(dlg18, "_ffmpeg_frame_timeout_var") and hasattr(dlg18, "_ffmpeg_run_budget_var")
        if has18:
            dlg18._ffmpeg_frame_timeout_var.set(45); dlg18._ffmpeg_run_budget_var.set(5000)
        ch18 = dlg18._rescan_changed()
        dlg18._save_close(); root.update()
        _check("T18b Tools tab spinboxes save the limits (clamped: 5000 → 1800); no rescan offered",
               has18 and fake_settings.get("ffmpeg_frame_timeout_sec") == 45 and fake_settings.get("ffmpeg_run_budget_sec") == 1800
               and ch18["any"] is False,
               f"has={has18} saved={fake_settings.get('ffmpeg_frame_timeout_sec')}/{fake_settings.get('ffmpeg_run_budget_sec')} ch={ch18}")
    except Exception as e:
        _check("T18 FFmpeg limits", False, traceback.format_exc())

    # ── Test 19: Esc / Cancel / [X] ask before discarding changes (v0.19.2 B44) ── ### NEW v0.19.2 B44 ###
    import settings_dialog as _sdmod
    _asked = []
    _answer = {"v": False}
    _orig_ask = _sdmod.messagebox.askyesno
    _sdmod.messagebox.askyesno = lambda *a, **k: (_asked.append(a[0] if a else k.get("title")) or _answer["v"])
    try:
        dlg19 = _in_loop(lambda: SettingsDialog(root, tab=1, ctx=ctx)); root.update()
        esc_bound = "_cancel_close" in dlg19.bind("<Escape>") or bool(dlg19.bind("<Escape>"))
        dlg19._cancel_close(); root.update()          # what Esc runs (synthetic key events need the focus)
        _check("T19a nothing changed → Esc (bound) closes without a question",
               esc_bound and not dlg19.winfo_exists() and not _asked, f"bound={esc_bound} exists={dlg19.winfo_exists()} asked={_asked}")
        before = dict(fake_settings)
        dlg19b = _in_loop(lambda: SettingsDialog(root, tab=1, ctx=ctx)); root.update()
        dlg19b._tmdb_var.set("CHANGED-B44")
        _answer["v"] = False; dlg19b._cancel_close(); root.update()
        stay = dlg19b.winfo_exists()
        _answer["v"] = True; dlg19b.tk.call(dlg19b.protocol("WM_DELETE_WINDOW")); root.update()
        _check("T19b a change → Cancel asks 'Discard your changes?'; No keeps the dialog, Yes ([X]) closes; nothing saved",
               stay and not dlg19b.winfo_exists() and _asked == ["Discard your changes?", "Discard your changes?"]
               and fake_settings.get("tmdb_api_key") == before.get("tmdb_api_key"),
               f"stay={stay} asked={_asked} tmdb={fake_settings.get('tmdb_api_key')!r}")
    except Exception as e:
        _check("T19 discard question", False, traceback.format_exc())
    finally:
        _sdmod.messagebox.askyesno = _orig_ask

    # ── Test 20: right-click "Repeat" setting (v0.19.2 B57) ───────────────────  ### NEW v0.19.2 B57 ###
    try:
        dlg20 = _in_loop(lambda: SettingsDialog(root, tab=9, ctx=ctx)); root.update()
        has20 = hasattr(dlg20, "_ctx_repeat_var") and dlg20._ctx_repeat_var.get() is True
        dlg20._ctx_repeat_var.set(False)
        ch20 = dlg20._rescan_changed()
        dlg20._save_close(); root.update()
        _check("T20 'Repeat: <last action>' checkbox (User Interface, default ON) saves OFF; key in defaults; no rescan",
               has20 and DEFAULT_SETTINGS.get("ctx_repeat_last") is True and fake_settings.get("ctx_repeat_last") is False and ch20["any"] is False,
               f"has={has20} saved={fake_settings.get('ctx_repeat_last')!r} ch={ch20}")
    except Exception as e:
        _check("T20 ctx_repeat_last", False, traceback.format_exc())

    # ── Test 22: "Show the Ignored folders window after a scan" (v0.19.2 B53) ─  ### NEW v0.19.2 B53 ###
    try:
        dlg22 = _in_loop(lambda: SettingsDialog(root, tab=9, ctx=ctx)); root.update()
        has22 = hasattr(dlg22, "_scan_ignored_report_var") and dlg22._scan_ignored_report_var.get() is True
        dlg22._scan_ignored_report_var.set(False)
        ch22 = dlg22._rescan_changed()
        dlg22._save_close(); root.update()
        _check("T22 'Ignored folders window after a scan' checkbox (User Interface, default ON) saves OFF; no rescan",
               has22 and DEFAULT_SETTINGS.get("scan_ignored_report") is True and fake_settings.get("scan_ignored_report") is False
               and ch22["any"] is False, f"has={has22} saved={fake_settings.get('scan_ignored_report')!r} ch={ch22}")
    except Exception as e:
        _check("T22 scan_ignored_report", False, traceback.format_exc())

    # ── Test 23: "Dark title bars" (v0.19.2 B51) ─────────────────────────────  ### NEW v0.19.2 B51 ###
    try:
        dlg23 = _in_loop(lambda: SettingsDialog(root, tab=9, ctx=ctx)); root.update()
        has23 = hasattr(dlg23, "_dark_title_var") and dlg23._dark_title_var.get() is True
        dlg23._dark_title_var.set(False)
        ch23 = dlg23._rescan_changed()
        dlg23._save_close(); root.update()
        _check("T23 'Dark title bars' checkbox (User Interface, default ON) saves OFF; no rescan",
               has23 and DEFAULT_SETTINGS.get("dark_title_bar") is True and fake_settings.get("dark_title_bar") is False
               and ch23["any"] is False, f"has={has23} saved={fake_settings.get('dark_title_bar')!r} ch={ch23}")
    except Exception as e:
        _check("T23 dark_title_bar", False, traceback.format_exc())

    # ── Test 24: "Check for updates at start" (v0.19.2 B50) ──────────────────  ### NEW v0.19.2 B50 ###
    try:
        dlg24 = _in_loop(lambda: SettingsDialog(root, tab=9, ctx=ctx)); root.update()
        has24 = hasattr(dlg24, "_check_updates_var") and dlg24._check_updates_var.get() is False
        dlg24._check_updates_var.set(True)
        ch24 = dlg24._rescan_changed()
        dlg24._save_close(); root.update()
        _check("T24 'Check for updates at start' checkbox (User Interface, default OFF) saves ON; no rescan",
               has24 and DEFAULT_SETTINGS.get("check_updates") is False and fake_settings.get("check_updates") is True
               and ch24["any"] is False, f"has={has24} saved={fake_settings.get('check_updates')!r} ch={ch24}")
    except Exception as e:
        _check("T24 check_updates", False, traceback.format_exc())

    # ── Test 21: Settings → Tools shows where FFmpeg was found (v0.19.2 B58) ──  ### NEW v0.19.2 B58 ###
    try:
        dlg21 = _in_loop(lambda: SettingsDialog(root, tab=0, ctx=ctx)); root.update()
        t21 = dlg21._ff_how_lbl.cget("text") if hasattr(dlg21, "_ff_how_lbl") else ""
        _check("T21 Tools tab shows 'FFmpeg: …' (where / how found) and has 'Search again'",
               t21.startswith("FFmpeg:") and hasattr(dlg21, "_ffmpeg_search_again"), f"label={t21!r}")
        dlg21.destroy()
    except Exception as e:
        _check("T21 FFmpeg found label", False, traceback.format_exc())

    # ── Tests 32–34: Save & Apply / load safety (v0.19.4 B94) ────────────────  ### NEW v0.19.4 B97 ###
    from tkinter import messagebox as _mb97
    _errs97 = []
    _orig_err97 = _mb97.showerror
    _mb97.showerror = lambda title, msg, **k: _errs97.append((title, msg))   # no modal box in the harness
    try:
        # T32: settings.json could not be written → window stays open, nothing applied
        try:
            dlg32 = _in_loop(lambda: SettingsDialog(root, tab=9, ctx=ctx)); root.update()
            before32 = fake_settings.get("check_updates")
            dlg32._check_updates_var.set(not before32)
            _orig_save32 = ctx.save_settings
            ctx.save_settings = lambda s: False
            try:
                dlg32._save_close(); root.update()
            finally:
                ctx.save_settings = _orig_save32
            alive32 = bool(dlg32.winfo_exists())
            _check("T32 failed save: 'Settings not saved', the window stays open, the live settings unchanged",
                   alive32 and fake_settings.get("check_updates") == before32
                   and any(t == "Settings not saved" for t, _m in _errs97),
                   f"alive={alive32} value={fake_settings.get('check_updates')!r} errors={_errs97}")
            if alive32:
                dlg32.destroy()
        except Exception:
            _check("T32 failed save", False, traceback.format_exc())

        # T33: a bad tag line is named; no value is applied, not even the valid ones
        try:
            _errs97.clear()
            dlg33 = _in_loop(lambda: SettingsDialog(root, tab=0, ctx=ctx)); root.update()
            before33 = fake_settings.get("max_nfo_kb")
            dlg33._max_nfo_kb_var.set(int(before33 or 50) + 11)
            dlg33._health_mode_var.set("nfo_xml")              # v0.19.6 TR1c: the tag pairs are editable in mode 2 only
            dlg33._tags_text.delete("1.0", "end")
            dlg33._tags_text.insert("1.0", "rating\tRating\tRating\t5%\n")
            dlg33._save_close(); root.update()
            alive33 = bool(dlg33.winfo_exists())
            _check("T33 bad tag line ('5%'): named in the error, nothing applied, the window stays open",
                   alive33 and fake_settings.get("max_nfo_kb") == before33
                   and any("Tag pairs: line 1: the tolerance '5%'" in m for _t, m in _errs97),
                   f"alive={alive33} value={fake_settings.get('max_nfo_kb')!r} errors={_errs97}")
            if alive33:
                dlg33.destroy()
        except Exception:
            _check("T33 bad tag line", False, traceback.format_exc())
    finally:
        _mb97.showerror = _orig_err97

    # T35–T37: the new keys of v0.19.4 (I19 library_kinds, L3 movie_panel_shown / movie_panel_width)  ### NEW v0.19.4 ###
    try:
        _schema37 = json.load(open(next(q for q in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings_schema.json"),
                                        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "settings_schema.json"))
                                  if os.path.isfile(q)),
                                   encoding="utf-8"))["properties"]
        fake_settings["library_kinds"] = {"c:/lib": "movies"}
        fake_settings["movie_panel_shown"] = False
        fake_settings["movie_panel_width"] = 410
        dlg35 = _in_loop(lambda: SettingsDialog(root, tab=9, ctx=ctx)); root.update()
        dlg35._save_close(); root.update()
        for _t, _k, _dv in (("T35", "library_kinds", {}), ("T36", "movie_panel_shown", True), ("T37", "movie_panel_width", 320)):
            _kept = {"library_kinds": {"c:/lib": "movies"}, "movie_panel_shown": False, "movie_panel_width": 410}[_k]
            _check(f"{_t} key {_k}: default {_dv!r} (model + schema), kept by Save & Apply (no widget resets it)",
                   DEFAULT_SETTINGS.get(_k) == _dv and _schema37.get(_k, {}).get("default") == _dv
                   and fake_settings.get(_k) == _kept, f"default={DEFAULT_SETTINGS.get(_k)!r} saved={fake_settings.get(_k)!r}")
    except Exception:
        _check("T35-T37 new keys", False, traceback.format_exc())

    # T38–T42: the B110 keys of v0.19.4 (collections)  ### NEW v0.19.4 B110 ###
    try:
        _schema42 = json.load(open(next(q for q in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings_schema.json"),
                                        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "settings_schema.json"))
                                  if os.path.isfile(q)),
                                   encoding="utf-8"))["properties"]
        _hrs42 = _schema42.get("health_rules", {}).get("properties", {})
        for _t, _k, _dv, _top in (("T38", "group_by_collection", False, True), ("T39", "collection_folder", "", True),
                                  ("T40", "collection_mismatch", True, False), ("T41", "collection_name_lang", "auto", True),
                                  ("T42", "collection_artwork", True, False)):
            _dm = DEFAULT_SETTINGS.get(_k) if _top else DEFAULT_SETTINGS["health_rules"].get(_k)
            _ds = (_schema42.get(_k) if _top else _hrs42.get(_k)) or {}
            _check(f"{_t} key {_k}: default {_dv!r} in the model and the schema", _dm == _dv and _ds.get("default") == _dv,
                   f"model={_dm!r} schema={_ds.get('default')!r}")
        fake_settings["collection_folder"] = "c:/sets"
        fake_settings["group_by_collection"] = True
        dlg42 = _in_loop(lambda: SettingsDialog(root, tab=8, ctx=ctx)); root.update()
        _vals42 = (dlg42._coll_folder_var.get(), bool(dlg42._group_coll_var.get()))
        _other42 = tempfile.mkdtemp(prefix="hn_sets_")                  # v0.19.4 F19: a folder that exists (a missing one asks)
        dlg42._coll_folder_var.set(_other42); dlg42._group_coll_var.set(False)
        dlg42._save_close(); root.update()
        _check("T38/T39 NFO / XML tab: the Collections section shows and saves the folder and the group switch",
               _vals42 == ("c:/sets", True) and fake_settings.get("collection_folder") == _other42
               and fake_settings.get("group_by_collection") is False, f"{_vals42} → {fake_settings.get('collection_folder')!r}")
    except Exception:
        _check("T38-T42 B110 keys", False, traceback.format_exc())

    # T44–T46: v0.20.0 UI1a — Interface language (saved at once, not an unsaved change, Restart now)  ### NEW v0.20.0 UI1a ###
    try:
        import mc_i18n as _i18n44
        _saved44 = []
        _orig44 = ctx.save_settings
        ctx.save_settings = lambda s: (_saved44.append(dict(s)), True)[1]
        fake_settings.pop("ui_language", None)
        dlg44 = _in_loop(lambda: SettingsDialog(root, tab=9, ctx=ctx)); root.update()
        _opts44 = dlg44.ui_language_options("pt_BR")
        _first44 = dlg44._ui_language_var.get()
        _labels44 = list(dlg44._ui_language_combo.cget("values"))
        dlg44._ui_language_var.set(_labels44[2]); _c44 = dlg44._ui_language_picked()          # Português (Brasil)
        _after_pick44 = (fake_settings.get("ui_language"), len(_saved44), _saved44[-1].get("ui_language") if _saved44 else None)
        _changes44 = dlg44._has_changes()
        dlg44._ui_language_var.set(_labels44[0]); dlg44._ui_language_picked()                 # Same as Windows
        _after_same44 = ("ui_language" in fake_settings, len(_saved44))
        _check("T44 Interface language: 'Same as Windows (…)' first, then English / Português (Brasil) / Español; a pick is saved at once",
               [c for c, _l in _opts44] == ["", "en", "pt_BR", "es"] and _opts44[0][1] == "Same as Windows (Português (Brasil))"
               and _opts44[2][1] == "Português (Brasil)" and _opts44[3][1] == "Español" and _first44 == _labels44[0]
               and _c44 == "pt_BR" and _after_pick44 == ("pt_BR", 1, "pt_BR") and _after_same44 == (False, 2),
               f"opts={_opts44} first={_first44!r} pick={_after_pick44} same={_after_same44}")
        _check("T45 Interface language: a pick is not an unsaved change (no discard question); the note and Restart now are shown",
               _changes44 is False and dlg44._ui_language_note.cget("text") == _i18n44.t("ui.lang.next_start")
               and "Restart now" in dlg44._ui_restart_btn.cget("text"), f"changes={_changes44}")
        dlg44._s["ui_language"] = "es"
        dlg44._save_close(); root.update()
        _kept44 = fake_settings.get("ui_language")
        fake_settings.pop("ui_language", None)
        dlg44b = _in_loop(lambda: SettingsDialog(root, tab=9, ctx=ctx)); root.update()
        dlg44b._save_close(); root.update()
        _check("T46 Save & Apply keeps a stored ui_language and never writes one by itself (no saved default)",
               _kept44 == "es" and "ui_language" not in fake_settings and "ui_language" not in DEFAULT_SETTINGS,
               f"kept={_kept44!r} after={fake_settings.get('ui_language')!r}")
        ctx.save_settings = _orig44
    except Exception:
        _check("T44-T46 Interface language", False, traceback.format_exc())

    # T47–T48: v0.20.0 HP1d — health presets at the top of Health Rules  ### NEW v0.20.0 HP1d ###
    try:
        import settings_model as _smh
        from tkinter import messagebox as _mbh
        _ask_h, _asked_h = _mbh.askyesno, []
        _mbh.askyesno = lambda *a, **k: (_asked_h.append(a[:1]), True)[1]
        _keep_h = (dict(fake_settings.get("health_rules") or {}), fake_settings.get("health_preset"), fake_settings.get("health_mode"))
        dlg47 = _in_loop(lambda: SettingsDialog(root, tab=10, ctx=ctx)); root.update()
        _mode47 = dlg47._health_mode_var.get()
        _start47 = dlg47._health_preset_var.get()
        dlg47._health_preset_var.set("easy"); dlg47._health_preset_chosen("easy"); root.update()
        _easy47 = (dlg47._health_preset_var.get(), all(dlg47._hp_rule_values().get(k) == v
                                                        for k, v in _smh.health_preset_values("easy", _mode47).items()))
        _n_ask1 = len(_asked_h)
        dlg47._hr_vars["missing_video_file"].set(False); root.update()
        _custom47 = dlg47._health_preset_var.get()
        dlg47._health_preset_var.set("tight"); dlg47._health_preset_chosen("tight"); root.update()
        _tight47 = (dlg47._health_preset_var.get(), len(_asked_h) - _n_ask1, dlg47._hr_str_vars["video_quality_minimum_level"].get())
        _other_mode = "nfo_xml" if _mode47 != "nfo_xml" else "nfo"
        dlg47._health_mode_var.set(_other_mode); root.update()
        _mode_follow47 = (dlg47._health_preset_var.get(), dlg47._hr_vars["missing_folder"].get(),
                          _smh.HEALTH_PRESET_BY_MODE["missing_folder"][_other_mode])
        dlg47._save_close(); root.update()
        _check("T47 Health preset: Easy sets every rule of the table (no question when the rules equal a preset); one manual "
               "change shows Custom; Tight then asks once and sets 1080p; a health-mode change keeps Tight (folder.jpg by mode)",
               _easy47 == ("easy", True) and _custom47 == "custom" and _tight47 == ("tight", 1, "1080p")
               and _mode_follow47[0] == "tight" and _mode_follow47[1] == _mode_follow47[2],
               f"start={_start47} easy={_easy47} asks1={_n_ask1} custom={_custom47} tight={_tight47} mode={_mode_follow47}")
        _check("T48 Save & Apply stores health_preset and the preset's rules", fake_settings.get("health_preset") == "tight"
               and (fake_settings.get("health_rules") or {}).get("video_quality_minimum_level") == "1080p",
               f"{fake_settings.get('health_preset')}")
        fake_settings["health_rules"], fake_settings["health_preset"], fake_settings["health_mode"] = _keep_h
        if _keep_h[1] is None:
            fake_settings.pop("health_preset", None)
        _mbh.askyesno = _ask_h
    except Exception:
        _check("T47-T48 Health preset", False, traceback.format_exc())

    # T34: a wrongly typed key in settings.json gets its default on load (and saves again)
    try:
        import settings_controller as _sc97
        _cp97, _st97 = _sc97.CONFIG_PATH, list(_sc97.SETTINGS_MIGRATION_STATUS)
        _td97 = tempfile.mkdtemp(prefix="mc_harness_b97_")
        _sc97.CONFIG_PATH = os.path.join(_td97, "settings.json")
        try:
            with open(_sc97.CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump({"health_rules": None, "dark_theme": "yes", "max_nfo_kb": 61}, f)
            l34 = _sc97.load_settings()
            saved34 = _sc97.save_settings(l34)
        finally:
            _sc97.CONFIG_PATH = _cp97
            _sc97.SETTINGS_MIGRATION_STATUS[:] = _st97
            try:
                for _n in os.listdir(_td97):
                    os.remove(os.path.join(_td97, _n))
                os.rmdir(_td97)
            except OSError:
                pass
        _check("T34 wrongly typed keys (health_rules null, dark_theme 'yes') reset to the default on load; saves again",
               isinstance(l34.get("health_rules"), dict) and l34.get("dark_theme") == DEFAULT_SETTINGS["dark_theme"]
               and l34.get("max_nfo_kb") == 61 and saved34 is True,
               f"health_rules={type(l34.get('health_rules')).__name__} dark_theme={l34.get('dark_theme')!r} saved={saved34}")
    except Exception:
        _check("T34 wrongly typed keys", False, traceback.format_exc())

    # ── Teardown ──────────────────────────────────────────────────────────────
    try:
        root.destroy()
    except Exception:
        pass

    # ── Summary ───────────────────────────────────────────────────────────────
    print()
    print("=" * 60)
    total = len(_PASS) + len(_FAIL)
    print(f"Results: {len(_PASS)}/{total} passed")
    if _FAIL:
        print(f"Failed:  {', '.join(_FAIL)}")
    else:
        print("All tests passed.")
    print("=" * 60)
    return len(_FAIL) == 0


if __name__ == "__main__":
    ok = run_all()
    sys.exit(0 if ok else 1)
