# =============================================================================
# settings_model.py
# Metadata & MediaClinic — Pure Data Model
# Version: 0.19.3                                              ### MODIFIED v0.19.3 ###
# Author:  Luiz Junqueira & Claude AI
#
# PURPOSE
# -------
# Single source of truth for all pure data that the settings subsystem
# depends on:
#   - Application defaults (_DEFAULT_SETTINGS / DEFAULT_SETTINGS)
#   - Default NFO↔XML tag comparison pairs
#   - World language list
#   - Image quality tier tables and classification logic
#
# RULES (enforced by CLAUDE_RULES.md)
# ------------------------------------
#   • NO imports of tkinter, subprocess, shutil, os, or any I/O module
#   • NO side effects at module level beyond defining constants
#   • NO references to SETTINGS (the live dict) — only DEFAULT_SETTINGS
#   • All functions are pure (same input → same output, no state mutation)
#
# CONSUMERS
# ---------
#   mediaclinic.py      — imports DEFAULT_SETTINGS, quality tiers, helpers
#   settings_controller.py — imports DEFAULT_SETTINGS
#   settings_context.py    — imports SettingsContext (defined here)
#   settings_dialog.py     — reads context.defaults, context.poster_quality_tiers …
# =============================================================================

# ── Default settings ──────────────────────────────────────────────────────────
DEFAULT_SETTINGS = {
    "ffmpeg_path":        "",
    "text_editor":        "",          # path to preferred text editor exe
    "scraper_path":       "",          # path to video scraper exe
    "last_folder":        "",
    "last_results":       [],
    "sort_option":        "Movie Name (A-Z)",
    "sort_spec":          [{"key": "movie_name", "dir": "asc"}],   ### NEW v0.19.3 B63 — up to 3 sort levels ###
    "sort_presets":       [],                                       ### NEW v0.19.3 B63 — the user's sort presets ###
    "extract_timeout":    60,
    "use_ffprobe":        True,        # ffprobe checkbox
    "lang_ok_code":       "PT",        # language for "OK?" column (the main language; also the TMDB language)
    "lang_ok_more":       [],          # NEW v0.20.2 LW: other languages the user watches in (ISO 639-1); a movie is
                                       # OK with audio or subtitles in ANY of lang_ok_code + these
    # Improvement thresholds
    "improve_checks": {
        "large_xml":      True,
        "nfo_xml_diff":   True,
        "ffprobe_diff":   True,
        "poster_folder":  True,
        "proportions":    True,
        "backdrops":      True,
    },
    "max_nfo_kb":         50,
    "max_xml_kb":         25,
    "min_backdrops":      5,
    "tag_pairs":          None,        # None = use DEFAULT_TAG_PAIRS
    # Phase 2 — API keys
    "tmdb_api_key":       "",
    "omdb_api_key":       "",
    "fanarttv_api_key":    "",         # NEW v0.19.1 I10: personal fanart.tv API key
    "fanarttv_client_key": "",         # NEW v0.19.1 I10: optional fanart.tv VIP (client) key
    # Phase 2 — Browser
    "default_browser":    "",          # path to browser exe; "" = system default
    # Phase 2 — Image minimum sizes (KB); 0 = skip check
    "min_poster_kb":      100,
    "min_folder_kb":      100,
    "min_fanart_kb":      200,
    # Phase 2 — Backdrop extraction count
    "backdrop_count":     10,
    # v0.10.0 — UI preferences
    "alternating_rows":   True,
    "show_header_tips":   True,        # v0.10.5 — show column header tooltips
    # v0.11.0 — Image quality resolution tiers      ### UPDATED v0.16.1 ###
    "poster_quality_level":  "1080p",   # default poster/folder quality minimum
    "folder_quality_level":  "1080p",
    "fanart_quality_level":  "1080p",
    "fanart_accept_168":     False,    # accept 16:8 (~1.50) ratio as valid
    "poster_accept_34":      False,    # accept 3:4 (0.75) ratio as valid (v0.12.0)
    "show_image_size":       False,    # show Size columns alongside Quality columns
    # Phase 2 — Genre list (one per line; stored as newline-joined string)
    "genre_list":         (
        "Action\nAdventure\nAnimation\nBiography\nComedy\nCrime\nDocumentary\nDrama\n"   # v0.20.3 GN1: + Biography
        "Family\nFantasy\nHistory\nHorror\nMusic\nMystery\nRomance\n"
        "Science Fiction\nThriller\nWar\nWestern"
    ),
    # Phase 2 — Metadata source (future scraper target)
    "metadata_source":    "tmdb",      # "tmdb" | "omdb"
    # v0.12.0 — Backup folder maintenance
    "max_backup_size_mb":    500,
    "backup_cleanup_enabled": True,
    # v0.12.0 — UI preferences (extended)
    "compact_mode":          False,
    "dark_theme":            True,
    "auto_fit_columns":      True,
    "rating_apply_all_movies": False,    ### NEW v0.15.0 ###
    "rating_use_more_votes":   False,    ### NEW v0.15.0 ###
    "column_widths":           {},       # ADDED_BY_CLAUDE_v18: persisted column widths keyed by column id
    "export_prefs":            {},       # NEW v0.18.3: last choices of the Export Movie List dialog
    "scan_workers":            6,        # NEW v0.18.4: parallel folder/metadata/image workers (1-16)
    "ffprobe_workers":         2,        # NEW v0.18.4: parallel ffprobe processes (1-8)
    "hidden_columns":          ["library", "collection"],  # NEW v0.18.4: column ids hidden via Tools → Choose Columns (v0.19.0: Library hidden by default)
    "library_folders":         [],       # NEW v0.19.0: library (root) folders; migrated from last_folder
    "library_filter":          "",       # NEW v0.19.0: "" = all libraries, else one root shown/scanned
    "window_geometry":         {},       # NEW v0.19.0: {window_id: {"geometry": "WxH+X+Y", "zoomed": bool}}
    "api_pauses":              {},       # NEW v0.19.1 B22: {service: {"until": ISO time, "kind": …, "message": …}}
    "ffprobe_cache_enabled":   True,     # NEW v0.19.1 I5: remember FFprobe results (ffprobe_cache.json)
    "ffmpeg_frame_timeout_sec": 20,      # NEW v0.19.2 B28: one frame of "Frames from movie" (5-300 s)
    "ffmpeg_run_budget_sec":   180,      # NEW v0.19.2 B28: one "Frames from movie" run (30-1800 s)
    "settings_migrations":     [],       # NEW v0.19.2 B35: one-time migrations already done (internal)
    "ctx_repeat_last":         True,     # NEW v0.19.2 B57: "Repeat: <last action>" line in the right-click menu
    "scan_ignored_report":     True,     # NEW v0.19.2 B53: show the "Ignored folders" window after a scan
    "dark_title_bar":          True,     # NEW v0.19.2 B51: dark Windows title bars (applied live)
    "check_updates":           False,    # NEW v0.19.2 B50: ask GitHub for a new release at start (once a day)
    "last_update_check":       "",       # NEW v0.19.2 B50: date of the last automatic check (YYYY-MM-DD)
    "skipped_version":         "",       # NEW v0.19.2 B50: "Skip this version" — no status-bar link for it
    "columns_introduced":      [],          # NEW v0.20.1 AC1 / RV12: new columns whose default visibility was decided once
    "artwork_language":        "library",   # NEW v0.20.1 TF3: "library" (the Lang OK? language) or an ISO 639-1 code
    "artwork_language_mode":   "prefer",    # NEW v0.20.1 TF3: "prefer" | "only"
    "artwork_textless_backgrounds": True,   # NEW v0.20.1 TF3: fanart / backdrops without text first
    "cert_countries":          [],          # NEW v0.20.2 CR: the accepted countries in order ([] = the app language's + US)
    "cert_max":                3,           # NEW v0.20.2 CR: the most values a list tag (FullCertifications …) keeps
    "rn_pattern":              1,           # NEW v0.20.2 RN: the renamer's folder pattern (1–6 built in, 7 = rn_custom)
    "rn_custom":               "",          # NEW v0.20.2 RN: the custom pattern ("{title} ({year}) [{quality}]")
    "rn_folder":               True,        # NEW v0.20.2 RN: rename the movie folder
    "rn_files":                True,        # NEW v0.20.2 RN: the files named after the video follow the folder
    "rn_title":                "local",     # NEW v0.20.2 RN: "local" (the movie's title) or "original"
    "rn_article":              False,       # NEW v0.20.2 RN: "Matrix, The"
    "rn_dots":                 False,       # NEW v0.20.2 RN: dots instead of spaces
    "image_fix_prefs":         {},       # NEW v0.19.2 F4: last choices of Fix image proportions / size (method per kind, ai_upscale, AI test result)
    "library_kinds":           {},       # NEW v0.19.4 I19: {library path: "movies" | "series"}; absent = "movies" (series from v0.22)
    "health_mode":             "nfo",    # NEW v0.19.6 TR1b: "nfo" (Kodi, Jellyfin, Emby, Plex, Infuse…), "nfo_xml" (+ movie.xml), "xml" (movie.xml only); existing users: "nfo_xml" by a migration
    "media_programs":          [],       # NEW v0.20.0 F3a-2: the programs ticked in Settings → Health Rules (media_profiles.PROGRAMS); [] = not chosen: today's behaviour
    "library_programs":        {},       # NEW v0.20.0 F3a-2: {library path key: [programs]} = Libraries… → Programs…; absent = as in Settings (library_nfo_only still drops MediaBrowser / MCM)
    "health_mode_asked":       False,    # NEW v0.19.6 TR1b: the start question (three buttons) was answered
    "first_start_pending":     False,    # NEW v0.20.0 6g (I34): True only for a new user (no settings.json yet) until the first-start window's Start
    "plex_nfo_checks":         "",       # NEW v0.20.0 6h (Plex test 2026-11-17): Plex reads no NFO — with ONLY Plex ticked, "off" switches the NFO / collection checks off, "on" keeps them, "" = not asked yet (they stay on)
    "programs_reasked":        False,    # NEW v0.20.2 FB5: the programs window seen once more (nothing ticked before v0.20.2)
    "programs_asked":          False,    # NEW v0.20.0 6g: the first-start programs question was answered (Start / Save / Not now); closing it asks again
    "health_preset":           "custom", # NEW v0.20.0 HP1d: "easy" / "medium" / "tight" / "custom"; a new user gets "tight" (settings_controller), an existing one the preset their rules equal
    "library_inactive":        {},       # NEW v0.20.0 5j: {library path key: True} = unticked in Libraries… (not scanned, rows hidden and kept)
    "library_nfo_only":        {},       # NEW v0.19.6 TR1: {library path: True (NFO files only, no XML checks) | False (asked, keep them)}; absent = not asked yet
    "movie_panel_shown":       True,     # NEW v0.19.4 L3: the selected-movie panel (D6: shown at the first start)
    "movie_panel_width":       320,      # NEW v0.19.4 L3: its width in px (double-click on the divider resets)
    "collection_folder":       "",       # NEW v0.19.4 B110g: Kodi's "Movie set information folder" ("" = off)
    "group_by_collection":     False,    # NEW v0.19.4 B110h: the movie table grouped by collection (D10: default off)
    "collection_name_lang":    "auto",   # NEW v0.19.4 P4: a collection's name language — "auto" or a fixed code (en, pt …)
    # v0.18.2 — Health Rules (configurable rule engine)        ### ADDED_BY_CLAUDE_v18.2 ###
    "health_rules": {
        # ── Group A: Critical Error Rules (default ON) ──────────────────────
        "missing_video_file":              True,
        "corrupt_nfo":                     True,
        "missing_nfo":                     True,
        "corrupt_xml":                     True,
        "missing_xml":                     True,
        "corrupt_poster":                  True,
        "corrupt_fanart":                  True,
        "corrupt_folder":                  True,
        "missing_imdb_id":                 True,
        "corrupt_imdb_id":                 True,
        "missing_tmdb_id":                 True,
        "single_source_level":             "error",   ### NEW v0.19.1 B24 — one of IMDb/TMDb missing: error | warning | off ###
        "no_source_level":                 "error",   ### NEW v0.19.1 B24 — no IMDb and no TMDb: error | warning | off ###
        "corrupt_tmdb_id":                 True,
        "rating_conflict":                 True,
        "no_audio_tracks":                 True,
        "video_quality_minimum":           True,
        "video_quality_minimum_level":     "720p",
        "votes_conflict":                  True,
        "genre_missing":                   True,
        "missing_movie_year":              True,
        # ── Group B: Warning Rules ───────────────────────────────────────────
        "multiple_video_files":            False,
        "imdb_id_partial":                 True,      ### NEW v0.18.3 — ID in one file only ###
        "tmdb_id_partial":                 True,      ### NEW v0.18.3 ###
        "duplicate_movie":                 True,      ### NEW v0.18.4 — same ID or title+year elsewhere ###
        "missing_poster":                  True,
        "missing_fanart":                  True,
        "profile_names_unread":            True,      ### NEW v0.20.0 F3c — a file in a name a ticked program does not read (only with programs ticked) ###
        "no_actor_info":                   False,     ### NEW v0.20.1 AC2 — no actor information (Tight preset only; a warning) ###
        "cert_settings":                   False,     ### NEW v0.20.2 CR — age ratings not as in Settings → Ratings (Tight only) ###
        "missing_folder":                  False,     ### MODIFIED v0.19.2 B35 — default OFF: no media server needs folder.jpg ###
        "folder_optional_with_kodi_poster": True,     ### NEW v0.19.1 B23 — no folder.jpg warning when a Kodi "<video>-poster" exists ###
        "xml_tags_old_readers":            True,      ### NEW v0.20.0 KR1.4 — movie.xml: an ID / the votes only in tags the old programs ignore ###
        "id_not_kodi":                     True,      ### NEW v0.20.0 KR1.1 — an ID only in <imdbid> / <tmdbid> (Kodi reads <uniqueid>) ###
        "nfo_name_not_kodi":               True,      ### NEW v0.19.1 B23 — NFO only as <folder>.nfo while the video has another name ###
        "nfo_online_art_links":            False,     ### NEW v0.20.0 RD9 — online artwork links for local artwork (Off in every preset) ###
        "nfo_unescaped_amp":               True,      ### NEW v0.19.2 B33 — a bare '&' in the NFO (Jellyfin may ignore the NFO) ###
        "multiple_nfo_files":              True,      ### NEW v0.19.2 F5 — movie.nfo and another readable NFO in one folder ###
        "stray_nfo":                       False,     ### NEW v0.20.3 NF1 — an NFO no program reads (off in every preset) ###
        "shared_folder_files":             True,      ### NEW v0.20.3 F6 — poster.jpg / movie.nfo … in a folder of several movies ###
        "poster_missing_with_folder":      False,     ### NEW v0.19.2 F5 — only folder.jpg: the servers use it as the poster ###
        "poster_proportion":               True,
        "fanart_proportion":               True,
        "folder_proportion":               True,
        "poster_folder_quality_minimum":   True,
        "poster_folder_quality_level":     "1080p",
        "fanart_quality_minimum":          True,
        "fanart_quality_level_minimum":    "1080p",
        "image_file_too_small":            True,      ### NEW v0.19.0 — below min_*_kb (warning) ###
        "image_format_mismatch":           True,      ### NEW v0.19.0 — e.g. PNG named .jpg (warning) ###
        "poster_folder_identical":         False,     ### MODIFIED v0.19.2 B35 — default OFF: servers use one of the two images ###
        "insufficient_backdrops":          True,
        "backdrop_min_count":              5,
        "backdrop_too_small":              True,
        "backdrop_min_avg_kb":             20,
        "missing_rating":                  True,
        "rating_warning":                  True,
        "suspicious_rating":               True,
        "suspicious_rating_threshold":     1.0,
        "genre_warning":                   True,
        "genre_only_in_xml":               True,      ### NEW v0.19.1 — NFO has no <genre>, XML has genres ###
        "genre_only_in_nfo":               True,      ### NEW v0.19.1 — XML has no <Genre>, NFO has genres ###
        "genre_nfo_wrong_tags":            True,      ### NEW v0.19.1 — <Genres>/<Genre> in the NFO ###
        "missing_votes":                   True,
        "votes_warning":                   True,
        "lang_not_ok":                     True,
        "missing_language_field":          True,
        "nfo_xml_too_large":               True,
        "required_audio_language":         False,     ### MODIFIED v0.20.2 LW — optional, stricter (off in every preset) ###
        "required_audio_language_code":    "ENG",
        "required_subtitle_language":      False,     ### MODIFIED v0.20.2 LW ###
        "required_subtitle_language_code": "POR",
        "missing_movie_title":             True,
        "title_mismatch":                  True,
        "collection_artwork":              True,      ### NEW v0.19.4 B110g — set folder / poster / fanart (only with a collection folder) ###
        "collection_set_nfo":              True,      ### NEW v0.20.1 CF2 — set.nfo missing / with a mistake (collection only; Kodi; a collection folder) ###
        "collection_mismatch":             True,      ### NEW v0.19.4 B110c — missing / different collection (TMDB) ###
        "title_sync_default":              "nfo",     ### NEW v0.19.3 B60 — Repair All, unclear title: "nfo" keeps the NFO title, "skip" reports ###
        "nfo_id_tags":                     "kodi",     ### NEW v0.20.0 RD12 — IDs written in the NFO: "all" (every tag style) / "kodi" (<uniqueid> only; existing ID tags still corrected) ###
        "id_format_invalid":               True,      ### NEW v0.19.3 I8 — IMDb tt + 7–9 digits, TMDb digits ###
        "year_premiered_differ":           True,      ### NEW v0.19.5 B126 ###
        "year_out_of_range":               True,      ### NEW v0.19.3 I8 — 1888 … next year + 1 ###
        "numeric_field_invalid":           True,      ### NEW v0.19.3 I8 — runtime / votes whole numbers, rating 0–10 ###
        "duplicate_single_tag":            True,      ### NEW v0.19.3 I8 — two <title>, <year> … ###
        "empty_required_tag":              False,     ### NEW v0.19.3 I8 — empty <title> / <plot> / <Overview> (default OFF) ###
        "unexpected_root":                 True,      ### NEW v0.19.3 I8 — NFO not <movie>, XML not <Item>/<Title> ###
        "folder_name_mismatch":            False,
    },
}

# ── Default NFO↔XML tag comparison pairs ──────────────────────────────────────
# Each tuple: (nfo_path, xml_path, label, numeric_tolerance_pct)
# nfo_path / xml_path: dot-separated path from root element
DEFAULT_TAG_PAIRS = [
    ("title",                               "LocalTitle",                  "Title",            0),
    ("originaltitle",                       "OriginalTitle",               "Original Title",   0),
    ("year",                                "ProductionYear",              "Year",             0),
    ("releasedate",                         "ReleaseDate",                 "Release Date",     0),
    ("releasedate",                         "PremiereDate",                "Premiere Date",    0),
    ("premiered",                           "PremiereDate",                "Premiered",        0),   # NEW v0.19.5 B126: Kodi reads premiered, not releasedate
    ("votes",                               "Votes",                       "Votes",            5),
    ("rating",                              "IMDBrating",                  "Rating (IMDB)",    5),
    ("rating",                              "Rating",                      "Rating",           5),
    ("id",                                  "IMDB_ID",                     "IMDB ID",          0),
    ("id",                                  "IMDB",                        "IMDB",             0),
    ("imdbid",                              "IMDB_ID",                     "IMDb ID",          0),
    ("imdbid",                              "IMDB",                        "IMDb",             0),
    ("tmdbid",                              "TMDbId",                      "TMDb ID",          0),
    ("tmdbid",                              "TMDB",                        "TMDb",             0),
    ("tmdbid",                              "TMDB_ID",                     "TMDb ID2",         0),
    ("country",                             "Country",                     "Country",          0),
    ("runtime",                             "RunningTime",                 "Runtime",          5),
    ("runtime",                             "Runtime",                     "Runtime2",         5),
    ("plot",                                "Overview",                    "Plot/Overview",    0),
    ("plot",                                "Synopsis",                    "Plot/Synopsis",    0),
    ("plot",                                "Plot",                        "Plot",             0),
    ("plot",                                "Description",                 "Plot/Desc",        0),
    ("outline",                             "Outline",                     "Outline",          0),
    ("genre",                               "Genres.Genre",                "Genre",            0),
    ("studio",                              "Studios.Studio",              "Studio",           0),
    ("director",                            "Director",                    "Director",         0),
    ("fileinfo.streamdetails.audio.channels",    "MediaInfo.Audio.Channels",   "Audio Channels",   5),
    ("fileinfo.streamdetails.audio.codec",       "MediaInfo.Audio.Codec",      "Audio Codec",      0),
    ("fileinfo.streamdetails.video.codec",       "MediaInfo.Video.Codec",      "Video Codec",      0),
    ("fileinfo.streamdetails.video.durationinseconds", "MediaInfo.Video.DurationSeconds", "Duration", 5),
    ("fileinfo.streamdetails.video.language",    "MediaInfo.Audio.Language",   "Video Language",   0),
    ("fileinfo.streamdetails.video.scantype",    "MediaInfo.Video.ScanType",   "Scan Type",        0),
    ("fileinfo.streamdetails.video.height",      "MediaInfo.Video.Height",     "Video Height",     0),
    ("fileinfo.streamdetails.video.width",       "MediaInfo.Video.Width",      "Video Width",      0),
]

# ── World languages (ISO 639-1 + display name) ────────────────────────────────
WORLD_LANGUAGES = [
    ("ZH", "Chinese"),    ("ES", "Spanish"),    ("EN", "English"),
    ("HI", "Hindi"),      ("AR", "Arabic"),     ("PT", "Portuguese"),
    ("BN", "Bengali"),    ("RU", "Russian"),    ("JA", "Japanese"),
    ("PA", "Punjabi"),    ("DE", "German"),     ("KO", "Korean"),
    ("FR", "French"),     ("TE", "Telugu"),     ("MR", "Marathi"),
    ("TR", "Turkish"),    ("TA", "Tamil"),      ("VI", "Vietnamese"),
    ("IT", "Italian"),    ("UR", "Urdu"),       ("FA", "Persian"),
    ("PL", "Polish"),     ("NL", "Dutch"),      ("UK", "Ukrainian"),
    ("MS", "Malay"),      ("SV", "Swedish"),    ("DA", "Danish"),
    ("FI", "Finnish"),    ("NO", "Norwegian"),  ("EL", "Greek"),
]

# ── ISO 639-1 → ISO 639-2 mapping (v0.18.2) ──────────────────────────────────
# Used to normalise external subtitle language tags for health rule comparison.
ISO_639_1_TO_2 = {                                               ### ADDED_BY_CLAUDE_v18.2 ###
    "AF": "AFR", "SQ": "ALB", "AR": "ARA", "HY": "ARM", "EU": "BAQ",
    "BE": "BEL", "BN": "BEN", "BS": "BOS", "BG": "BUL", "CA": "CAT",
    "ZH": "ZHO", "HR": "HRV", "CS": "CZE", "DA": "DAN", "NL": "NLD",
    "EN": "ENG", "ET": "EST", "FI": "FIN", "FR": "FRE", "GL": "GLG",
    "KA": "GEO", "DE": "GER", "EL": "GRE", "HE": "HEB", "HI": "HIN",
    "HU": "HUN", "IS": "ICE", "ID": "IND", "IT": "ITA", "JA": "JPN",
    "KK": "KAZ", "KO": "KOR", "LV": "LAV", "LT": "LIT", "MK": "MAC",
    "MS": "MAY", "NO": "NOR", "PL": "POL", "PT": "POR", "RO": "RUM",
    "RU": "RUS", "SR": "SRP", "SK": "SLO", "SL": "SLV", "ES": "SPA",
    "SW": "SWA", "SV": "SWE", "TH": "THA", "TR": "TUR", "UK": "UKR",
    "UR": "URD", "VI": "VIE",
}


# ══════════════════════════════════════════════════════════════════════════════
# NEW v0.19.1 B22 — one message + one piece of advice per kind of online failure
# (pure data, shared by the main app and the Settings → API Keys Validate buttons)
# ══════════════════════════════════════════════════════════════════════════════
API_FAILURE_KINDS = ("rate_limited", "daily_limit", "invalid_key", "offline", "server_error", "timeout")
_API_FAILURE_TEXT = {
    "rate_limited": ("{s} is receiving too many requests from this computer.",
                     "Wait about a minute and try again."),
    "daily_limit":  ("{s}: the free daily limit of 1,000 requests is used up.",
                     "Try again in a few hours or tomorrow.{other}"),
    "invalid_key":  ("{s} rejected the API key.",
                     "Check Settings → API Keys (Validate)."),
    "offline":      ("No internet connection, or {s} cannot be reached.",
                     "Check the connection and try again."),
    "server_error": ("{s} is not responding right now.",
                     "Try again in a few minutes; if it persists, in a few hours."),
    "timeout":      ("{s} did not answer in time.",
                     "Try again in a few minutes; if it persists, in a few hours."),
}
# a pause (seconds) starts after these kinds; "invalid_key" / "offline" do not pause
API_PAUSE_SECONDS = {"rate_limited": 60, "daily_limit": 2 * 3600, "server_error": 300, "timeout": 300}


def api_failure_text(service_label, kind, other_note="", cause=None, detail=None):
    """(message, advice) for a failure kind; other_note is appended to the
    daily-limit advice (e.g. " TMDb ratings still work.").
    ### v0.20.3 NE1 ### cause (network_cause) gives the real reason of an "offline" failure.
    ### v0.20.4 NC1 ### detail = (certificate detail, issuer) from certificate_detail() for a certificate failure."""
    msg, adv = _API_FAILURE_TEXT.get(kind, ("{s} could not be reached.", "Try again later."))
    d, issuer = detail if isinstance(detail, tuple) and len(detail) == 2 else (None, None)
    if d == "intercepted" and not issuer:
        d = None                                                # no name to show: the general certificate text
    cert = kind in ("offline", "timeout") and cause == "certificate" and d in _CERT_TEXT_EN
    if cert:
        msg, adv = _CERT_TEXT_EN[d]
    elif kind == "offline" and cause in _CAUSE_TEXT_EN:
        msg, adv = _CAUSE_TEXT_EN[cause]
    try:                                                         ### v0.20.0 AU23 — in the interface language ###
        import mc_i18n as _i18n
        k = f"au.fail.{kind if kind in _API_FAILURE_TEXT else 'other'}"
        if cert:
            k = f"net.cert.{d}"
        elif kind == "offline" and cause in _CAUSE_TEXT_EN:
            k = f"au.fail.cause.{cause}"
        if _i18n.has(k + ".msg"):
            return (_i18n.t(k + ".msg", s=service_label, issuer=issuer or ""),
                    _i18n.t(k + ".adv", other=other_note, s=service_label, issuer=issuer or ""))
    except ImportError:
        pass
    return (msg.format(s=service_label, issuer=issuer or ""),
            adv.format(other=other_note, s=service_label, issuer=issuer or ""))


### NEW v0.20.3 NE1 — the real cause of a network error (tester RealTMC: "No internet connection" while OMDb worked) ###
# The KIND stays "timeout" / "offline" (pauses, refusals and the run logic use it); the CAUSE only picks the message.
NETWORK_CAUSES = ("dns", "certificate", "ssl", "refused", "reset", "proxy", "unreachable")
_CAUSE_TEXT_EN = {
    "dns":         ("{s} cannot be reached: its address could not be looked up (DNS).",
                    "A DNS blocker (Pi-hole, AdGuard, NextDNS), a VPN or the router may block it; otherwise check the connection."),
    "certificate": ("{s} cannot be reached: the secure connection was refused (certificate problem).",
                    "Check the PC's date and time; antivirus web protection or a company network can also cause this."),
    "ssl":         ("{s} cannot be reached: the secure connection (SSL) failed.",
                    "Antivirus web protection, a proxy or a VPN may interfere; try again later."),
    "refused":     ("{s} refused the connection.",
                    "A firewall, VPN or proxy may block it; try again later."),
    "reset":       ("The connection to {s} was cut off.",
                    "A firewall, antivirus web protection or a VPN may block it; try again, and check those if it persists."),
    "proxy":       ("{s} cannot be reached through the proxy.",
                    "Check the proxy settings of the system."),
    "unreachable": ("{s} cannot be reached: the computer reports that the network is unreachable.",   # v0.20.4 WD1
                    "Check that the computer is connected and try again."),
}


### NEW v0.20.4 NC1 — why a certificate was refused (net_tls works it out when both of its verifiers refuse) ###
CERT_DETAILS = ("clock", "server_expired", "expired_unsure", "hostname", "intercepted")
_CERT_TEXT_EN = {
    "clock":          ("{s}: the site's certificate is not valid yet by this PC's clock.",
                       "This PC's date or time may be wrong: set them automatically in the system settings, then try "
                       "again."),
    "server_expired": ("{s}: the site's security certificate has expired.",
                       "This is on the site's side; try again later."),
    "expired_unsure": ("{s}: the security certificate looks expired.",
                       "Check this PC's date and time; if they are right, the site's certificate has expired: try "
                       "again later."),
    "hostname":       ("{s}: the certificate that came back is for another server.",
                       "A DNS filter, parental control or a hotel / public Wi-Fi login page may answer instead of the "
                       "site; check it, then try again."),
    "intercepted":    ('{s}: the site\'s certificate is issued by "{issuer}", which neither this PC nor the bundled '
                       'list trusts.',
                       "Antivirus web protection or a company proxy that inspects secure connections may cause this; "
                       "allow MediaClinic or the site in it, or pause that protection, then try again."),
}


def certificate_detail(reason):
    """(detail, issuer) of a certificate failure that net_tls diagnosed — from the exception or its URLError — or
    (None, None). Pure: reads the attributes net_tls sets (mc_tls_detail, mc_tls_issuer)."""
    for o in (reason, getattr(reason, "reason", None)):
        d = getattr(o, "mc_tls_detail", None)
        if d:
            return d, getattr(o, "mc_tls_issuer", None)
    return None, None


def network_cause(reason) -> "str | None":
    """The cause of a network error (an exception or its text): one of NETWORK_CAUSES, or None (unknown).
    Pure: the class name and the text only (socket / ssl are not imported here)."""
    names = {c.__name__ for c in type(reason).__mro__} if isinstance(reason, BaseException) else set()
    r = str(reason or "").lower()
    if "gaierror" in names or any(x in r for x in ("getaddrinfo failed", "name or service not known",
                                                    "nodename nor servname", "temporary failure in name resolution",
                                                    "no address associated", "errno 11001", "errno 11004",
                                                    "name resolution")):
        return "dns"
    if "SSLCertVerificationError" in names or "certificate" in r:
        return "certificate"
    if "proxy" in r or "tunnel connection failed" in r:
        return "proxy"
    if "ConnectionRefusedError" in names or "refused" in r or "10061" in r:
        return "refused"
    if names & {"ConnectionResetError", "ConnectionAbortedError"} or any(
            x in r for x in ("reset by peer", "forcibly closed", "10054", "10053", "connection aborted",
                             "eof occurred in violation", "unexpected eof")):
        return "reset"
    if "SSLError" in names or "ssl" in r:
        return "ssl"
    if any(x in r for x in ("network is unreachable", "no route to host", "host is unreachable", "10051", "10065",
                            "10050")):
        return "unreachable"
    return None


def classify_http_status(code, body_text=""):
    """Failure kind for an HTTP status (None = not a service failure, e.g. 404)."""
    b = (body_text or "").lower()
    if code == 429:
        return "rate_limited"
    if code == 401:
        return "daily_limit" if "limit" in b else "invalid_key"
    if 500 <= code <= 599:
        return "server_error"
    return None


# ### NEW v0.20.3 GN1 ### the default genre list until v0.20.2 (TMDB's movie genres without "TV Movie"): a saved list
# equal to it (any order or case) gets Biography once (settings migration v0203_biography); a list the user changed stays
OLD_DEFAULT_GENRES = ("Action", "Adventure", "Animation", "Comedy", "Crime", "Documentary", "Drama", "Family", "Fantasy",
                      "History", "Horror", "Music", "Mystery", "Romance", "Science Fiction", "Thriller", "War", "Western")


def genre_list_is_old_default(text) -> bool:
    """True when a saved genre list is the old default (same genres; order and case do not matter)."""
    if not isinstance(text, str):
        return False
    got = [g.strip().lower() for g in text.splitlines() if g.strip()]
    return sorted(got) == sorted(g.lower() for g in OLD_DEFAULT_GENRES)


def genre_list_with_biography(text) -> str:
    """The list with "Biography" added after "Animation" (or at its alphabetical place), the rest unchanged."""
    lines = [g.strip() for g in (text or "").splitlines() if g.strip()]
    if any(g.lower() == "biography" for g in lines):
        return "\n".join(lines)
    low = [g.lower() for g in lines]
    if "animation" in low:
        i = low.index("animation") + 1
    else:
        i = next((k for k, g in enumerate(low) if g > "biography"), len(lines))
    return "\n".join(lines[:i] + ["Biography"] + lines[i:])


def classify_network_reason(reason_text):
    """Failure kind for a network error text: "timeout" or "offline"."""
    r = (reason_text or "").lower()
    return "timeout" if ("timed out" in r or "timeout" in r) else "offline"


def normalize_lang_code(code: str) -> str:                       ### ADDED_BY_CLAUDE_v18.2 ###
    """
    Normalise a language tag to uppercase ISO 639-2 (3-letter).
    Handles: 2-letter ISO 639-1, 3-letter ISO 639-2 (any case), unknown.
    Returns the input uppercased if no mapping is found.
    """
    if not code:
        return "UND"
    c = code.strip().upper()
    if len(c) == 2:
        return ISO_639_1_TO_2.get(c, c)   # map 2→3; fall back to original
    return c                               # already 3-letter (or unknown)


# ── Quality level label lists (v0.18.2) ───────────────────────────────────────
# VIDEO_QUALITY_LEVELS must match the labels returned by classify_quality()
# in mediaclinic. DO NOT change these strings.
VIDEO_QUALITY_LEVELS = [                                         ### ADDED_BY_CLAUDE_v18.2 ###
    "4K UHD", "1440p", "1080p", "720p", "576p/DVD", "480p", "360p", "240p", "SD"
]

# POSTER/FANART quality levels must match POSTER_QUALITY_TIERS /
# FANART_QUALITY_TIERS labels. DO NOT change these strings.
POSTER_QUALITY_LEVELS = ["4K", "1440p", "1080p", "720p", "540p", "480p", "360p"]  ### ADDED_BY_CLAUDE_v18.2 ###
FANART_QUALITY_LEVELS  = ["4K", "1440p", "1080p", "720p", "540p", "480p", "360p"] ### ADDED_BY_CLAUDE_v18.2 ###

AUDIO_LANGUAGES = [                                              ### ADDED_BY_CLAUDE_v18.2 ###
    ("ENG", "English"),    ("POR", "Portuguese"), ("SPA", "Spanish"),
    ("FRE", "French"),     ("GER", "German"),      ("ITA", "Italian"),
    ("JPN", "Japanese"),   ("KOR", "Korean"),      ("ZHO", "Mandarin Chinese"),
    ("RUS", "Russian"),    ("ARA", "Arabic"),       ("HIN", "Hindi"),
    ("NLD", "Dutch"),      ("POL", "Polish"),       ("TUR", "Turkish"),
]

SUBTITLE_LANGUAGES = [                                           ### ADDED_BY_CLAUDE_v18.2 ###
    ("ENG", "English"),    ("POR", "Portuguese"), ("SPA", "Spanish"),
    ("FRE", "French"),     ("GER", "German"),      ("ITA", "Italian"),
    ("JPN", "Japanese"),   ("KOR", "Korean"),      ("ZHO", "Mandarin Chinese"),
    ("RUS", "Russian"),    ("ARA", "Arabic"),       ("HIN", "Hindi"),
    ("NLD", "Dutch"),      ("POL", "Polish"),       ("TUR", "Turkish"),
]

# ══════════════════════════════════════════════════════════════════════════════
# Image Quality Tier System  (updated v0.16.1)
# ══════════════════════════════════════════════════════════════════════════════
#
# Quality is resolution-driven.  Each tier is defined by a (width, height)
# minimum.  Classification always picks the HIGHEST tier whose thresholds
# are met (±5% tolerance).  The lowest tier absorbs all images below it.

# POSTER / FOLDER  (2:3 portrait, sorted best→worst)           ### v0.16.1 ###
POSTER_QUALITY_TIERS = [
    # (label,   min_w, min_h,  total_px,  est_size_str)
    ("4K",      2000,  3000,  6_000_000, "1.5–3.0 MB"),
    ("1440p",   1500,  2250,  3_375_000, "800 KB–1.5 MB"),
    ("1080p",   1000,  1500,  1_500_000, "300–600 KB"),
    ("720p",     666,  1000,    666_000, "150–250 KB"),
    ("540p",     540,   810,    437_400, "120–150 KB"),
    ("480p",     480,   720,    345_600, "70–120 KB"),
    ("360p",     360,   540,    194_400, "40–70 KB"),
]

# FANART  (16:9 landscape, sorted best→worst)                  ### v0.16.1 ###
FANART_QUALITY_TIERS = [
    # (label,   min_w, min_h,  total_px,  est_size_str)
    ("4K",      3840,  2160,  8_294_400, "2.0–4.5 MB"),
    ("1440p",   2560,  1440,  3_686_400, "1.0–2.0 MB"),
    ("1080p",   1920,  1080,  2_073_600, "400–800 KB"),
    ("720p",    1280,   720,    921_600, "200–350 KB"),
    ("540p",     960,   540,    518_400, "130–180 KB"),
    ("480p",     854,   480,    409_920, "80–130 KB"),
    ("360p",     640,   360,    230_400, "40–75 KB"),
]

# Tolerance margin (±5%) applied to dimension comparisons
_IMG_QUALITY_TOLERANCE = 0.05

# ### NEW v0.19.2 F4 ### — upscaling limits of Fix image proportions / size
# (F4.3b; fixed data, not a setting): (recommended up to, allowed with a
# warning up to) as a factor of the corrected size.  Above the second value
# a size is not offered.  Downscaling is always fine.
UPSCALE_LIMITS = {
    "plain": (1.25, 1.5),     # LANCZOS: "will look soft" above 1.25×
    "ai":    (2.0, 4.0),      # Real-ESRGAN 4× model: check the preview above 2×
}

# ### NEW v0.19.2 F4b ### — the optional AI upscaler, downloaded on request.
# Official release asset of xinntao/Real-ESRGAN (the newest release with a
# Windows build; v0.3.0 has no binaries), recorded 2026-10-22.  Every user
# download is checked against this size and SHA-256 before it is unpacked.
# Licences: the program (Real-ESRGAN-ncnn-vulkan) MIT, Real-ESRGAN and its
# models BSD-3-Clause — the zip holds neither text, so the app copies both
# from third_party\ next to the exe.
UPSCALER_DOWNLOAD = {
    "url":     "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/"
               "realesrgan-ncnn-vulkan-20220424-windows.zip",
    "size":    45_474_481,
    "sha256":  "abc02804e17982a3be33675e4d471e91ea374e65b70167abc09e31acb412802d",
    "release": "Real-ESRGAN v0.2.5.0 (realesrgan-ncnn-vulkan 20220424, Windows)",
    "exe":     "realesrgan-ncnn-vulkan.exe",
    "model":   "realesrgan-x4plus",
    "licences": ("LICENSE-Real-ESRGAN.txt", "LICENSE-Real-ESRGAN-ncnn-vulkan.txt"),
}


def classify_image_quality(width, height, image_type):
    """
    Classify image quality tier based on pixel dimensions.

    Parameters
    ----------
    width, height : int | None
        Actual image dimensions in pixels.
    image_type : str
        'poster', 'folder' (both use POSTER_QUALITY_TIERS) or 'fanart'.

    Returns
    -------
    str
        Tier label string.  "—" when dimensions are unavailable.
        The lowest tier (360p) absorbs all images below its threshold.
    """
    if not width or not height:
        return "—"
    if image_type in ("poster", "folder"):
        tiers = POSTER_QUALITY_TIERS
    elif image_type == "fanart":
        tiers = FANART_QUALITY_TIERS
    else:
        return "—"
    # MODIFIED_BY_CLAUDE_v18 — extracted shared tier-walk into single path
    tol = 1 - _IMG_QUALITY_TOLERANCE
    for label, mw, mh, _, _ in tiers:
        if width >= mw * tol and height >= mh * tol:
            return label
    return "360p"   # absorb all images below lowest tier


def poster_quality_sort_key(label):
    """Sort key for poster/folder quality (lower index = higher quality)."""
    order = {t[0]: i for i, t in enumerate(POSTER_QUALITY_TIERS)}
    return order.get(label, len(POSTER_QUALITY_TIERS) + 1)


def fanart_quality_sort_key(label):
    """Sort key for fanart quality (lower index = higher quality)."""
    order = {t[0]: i for i, t in enumerate(FANART_QUALITY_TIERS)}
    return order.get(label, len(FANART_QUALITY_TIERS) + 1)


def poster_quality_sort_key_missing_last(r, key, high_to_low):
    """
    Sort helper that always puts missing files at the extreme end.
    high_to_low=True  → higher quality first  → missing = last  (key 9999)
    high_to_low=False → lower quality first   → missing = first (key -1)
    """
    val = r.get(key)
    if val is None or val == "—":
        return 9999 if high_to_low else -1
    return poster_quality_sort_key(val)


def fanart_quality_sort_key_missing_last(r, key, high_to_low):
    """Same as poster_quality_sort_key_missing_last but for fanart tiers."""
    val = r.get(key)
    if val is None or val == "—":
        return 9999 if high_to_low else -1
    return fanart_quality_sort_key(val)


### NEW v0.20.0 HP1d — health presets Easy / Medium / Tight (plan 9f.8; the table the user approved on 2026-11-13 in
### HP1_HEALTH_PRESETS_PROPOSAL.md, generated from it).  Pure data: a preset sets the health-rule keys listed here and
### leaves every other key alone (the audio / subtitle language codes, title_sync_default, the KB limits, and a value
### key whose rule the preset turns off).  "by_mode": the value depends on the health mode (HEALTH_PRESET_BY_MODE).
HEALTH_PRESET_IDS = ("easy", "medium", "tight")
HEALTH_PRESET_DEFAULT = "medium"                # a new user starts here (v0.20.2 FB1, the user 2026-11-24: Medium — Tight
                                                # flagged almost every movie of a first tester; was "tight")
HEALTH_PRESET_BY_MODE = {'missing_folder': {'nfo': False, 'nfo_xml': True, 'xml': True}}
HEALTH_PRESETS = {
    'easy': {
        'xml_tags_old_readers': False, 'no_actor_info': False, 'cert_settings': False, 'nfo_online_art_links': False, 'profile_names_unread': True,
        'backdrop_too_small': False, 'collection_artwork': False, 'collection_set_nfo': False, 'collection_mismatch': False,
        'corrupt_fanart': True, 'corrupt_folder': True, 'corrupt_imdb_id': True, 'corrupt_nfo': True,
        'corrupt_poster': True, 'corrupt_tmdb_id': True, 'corrupt_xml': True, 'duplicate_movie': False,
        'duplicate_single_tag': False, 'empty_required_tag': False, 'fanart_proportion': False,
        'fanart_quality_minimum': False, 'folder_name_mismatch': False, 'folder_optional_with_kodi_poster': True,
        'folder_proportion': False, 'genre_missing': False, 'genre_nfo_wrong_tags': False,
        'genre_only_in_nfo': False, 'genre_only_in_xml': False, 'genre_warning': False, 'id_format_invalid': True,
        'id_not_kodi': True, 'image_file_too_small': False, 'image_format_mismatch': False, 'imdb_id_partial': False,
        'insufficient_backdrops': False, 'lang_not_ok': False, 'missing_fanart': False, 'missing_folder': 'by_mode',
        'missing_imdb_id': True, 'missing_movie_title': True, 'missing_movie_year': True, 'missing_nfo': True,
        'missing_poster': True, 'missing_rating': False, 'missing_tmdb_id': True, 'missing_video_file': True,
        'missing_votes': False, 'missing_xml': True, 'multiple_nfo_files': True, 'stray_nfo': False, 'shared_folder_files': True, 'multiple_video_files': False,
        'nfo_name_not_kodi': True, 'nfo_unescaped_amp': False, 'nfo_xml_too_large': False, 'no_audio_tracks': True,
        'no_source_level': 'warning', 'numeric_field_invalid': False, 'poster_folder_identical': False,
        'poster_folder_quality_minimum': False, 'poster_missing_with_folder': False, 'poster_proportion': False,
        'rating_conflict': False, 'rating_warning': False, 'required_audio_language': False,
        'required_subtitle_language': False, 'single_source_level': 'off', 'suspicious_rating': False,
        'title_mismatch': False, 'tmdb_id_partial': False, 'unexpected_root': False, 'video_quality_minimum': False,
        'votes_conflict': False, 'votes_warning': False, 'year_out_of_range': True, 'year_premiered_differ': False,
    },
    'medium': {
        'xml_tags_old_readers': True, 'no_actor_info': False, 'cert_settings': False, 'nfo_online_art_links': False, 'profile_names_unread': True,
        'backdrop_too_small': False, 'collection_artwork': False, 'collection_set_nfo': True, 'collection_mismatch': False,
        'corrupt_fanart': True, 'corrupt_folder': True, 'corrupt_imdb_id': True, 'corrupt_nfo': True,
        'corrupt_poster': True, 'corrupt_tmdb_id': True, 'corrupt_xml': True, 'duplicate_movie': True,
        'duplicate_single_tag': True, 'empty_required_tag': False, 'fanart_proportion': True,
        'fanart_quality_level_minimum': '720p', 'fanart_quality_minimum': True, 'folder_name_mismatch': False,
        'folder_optional_with_kodi_poster': True, 'folder_proportion': True, 'genre_missing': True,
        'genre_nfo_wrong_tags': True, 'genre_only_in_nfo': False, 'genre_only_in_xml': False, 'genre_warning': False,
        'id_format_invalid': True, 'id_not_kodi': True, 'image_file_too_small': True, 'image_format_mismatch': True,
        'imdb_id_partial': True, 'insufficient_backdrops': False, 'lang_not_ok': False, 'missing_fanart': True,
        'missing_folder': 'by_mode', 'missing_imdb_id': True, 'missing_movie_title': True,
        'missing_movie_year': True, 'missing_nfo': True, 'missing_poster': True, 'missing_rating': True,
        'missing_tmdb_id': True, 'missing_video_file': True, 'missing_votes': False, 'missing_xml': True,
        'multiple_nfo_files': True, 'stray_nfo': False, 'shared_folder_files': True, 'multiple_video_files': False, 'nfo_name_not_kodi': True,
        'nfo_unescaped_amp': True, 'nfo_xml_too_large': False, 'no_audio_tracks': True, 'no_source_level': 'error',
        'numeric_field_invalid': True, 'poster_folder_identical': False, 'poster_folder_quality_level': '720p',
        'poster_folder_quality_minimum': True, 'poster_missing_with_folder': False, 'poster_proportion': True,
        'rating_conflict': True, 'rating_warning': True, 'required_audio_language': False,
        'required_subtitle_language': False, 'single_source_level': 'warning', 'suspicious_rating': True,
        'suspicious_rating_threshold': 1.0, 'title_mismatch': True, 'tmdb_id_partial': True, 'unexpected_root': True,
        'video_quality_minimum': True, 'video_quality_minimum_level': '720p', 'votes_conflict': True,
        'votes_warning': True, 'year_out_of_range': True, 'year_premiered_differ': True,
    },
    'tight': {
        'xml_tags_old_readers': True, 'no_actor_info': True, 'cert_settings': True, 'nfo_online_art_links': False, 'profile_names_unread': True,
        'backdrop_min_avg_kb': 20, 'backdrop_min_count': 5, 'backdrop_too_small': True, 'collection_artwork': True, 'collection_set_nfo': True,
        'collection_mismatch': True, 'corrupt_fanart': True, 'corrupt_folder': True, 'corrupt_imdb_id': True,
        'corrupt_nfo': True, 'corrupt_poster': True, 'corrupt_tmdb_id': True, 'corrupt_xml': True,
        'duplicate_movie': True, 'duplicate_single_tag': True, 'empty_required_tag': True, 'fanart_proportion': True,
        'fanart_quality_level_minimum': '1080p', 'fanart_quality_minimum': True, 'folder_name_mismatch': True,
        'folder_optional_with_kodi_poster': True, 'folder_proportion': True, 'genre_missing': True,
        'genre_nfo_wrong_tags': True, 'genre_only_in_nfo': True, 'genre_only_in_xml': True, 'genre_warning': True,
        'id_format_invalid': True, 'id_not_kodi': True, 'image_file_too_small': True, 'image_format_mismatch': True,
        'imdb_id_partial': True, 'insufficient_backdrops': True, 'lang_not_ok': True, 'missing_fanart': True,
        'missing_folder': 'by_mode', 'missing_imdb_id': True, 'missing_movie_title': True,
        'missing_movie_year': True, 'missing_nfo': True, 'missing_poster': True, 'missing_rating': True,
        'missing_tmdb_id': True, 'missing_video_file': True, 'missing_votes': True, 'missing_xml': True,
        'multiple_nfo_files': True, 'stray_nfo': False, 'shared_folder_files': True, 'multiple_video_files': False, 'nfo_name_not_kodi': True,
        'nfo_unescaped_amp': True, 'nfo_xml_too_large': True, 'no_audio_tracks': True, 'no_source_level': 'error',
        'numeric_field_invalid': True, 'poster_folder_identical': False, 'poster_folder_quality_level': '1080p',
        'poster_folder_quality_minimum': True, 'poster_missing_with_folder': True, 'poster_proportion': True,
        'rating_conflict': True, 'rating_warning': True, 'required_audio_language': False,   # v0.20.2 LW: optional
        'required_subtitle_language': False, 'single_source_level': 'error', 'suspicious_rating': True,
        'suspicious_rating_threshold': 1.0, 'title_mismatch': True, 'tmdb_id_partial': True, 'unexpected_root': True,
        'video_quality_minimum': True, 'video_quality_minimum_level': '1080p', 'votes_conflict': True,
        'votes_warning': True, 'year_out_of_range': True, 'year_premiered_differ': True,
    },
}


def health_preset_values(preset, mode="nfo"):
    """{rule key: value} the preset sets in this health mode ("nfo", "nfo_xml", "xml"); {} for "custom" / unknown."""
    out = {}
    for k, v in HEALTH_PRESETS.get(preset, {}).items():
        out[k] = HEALTH_PRESET_BY_MODE.get(k, {}).get(mode, False) if v == "by_mode" else v
    return out


def apply_health_preset(rules, preset, mode="nfo"):
    """A copy of *rules* with the preset's values (keys the preset does not set are kept)."""
    out = dict(rules or {})
    out.update(health_preset_values(preset, mode))
    return out


def matching_health_preset(rules, mode="nfo"):
    """The preset whose values *rules* hold exactly ("tight" first), else "custom"."""
    r = rules or {}
    for p in ("tight", "medium", "easy"):
        if all(r.get(k) == v for k, v in health_preset_values(p, mode).items()):
            return p
    return "custom"
