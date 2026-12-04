# =============================================================================
# folder_classifier.py
# Metadata & MediaClinic — is a library sub-folder a movie folder? (pure)
# Version: 0.19.2                                              ### NEW v0.19.2 B53 ###
# Author:  Luiz Junqueira & Claude AI
#
# PURPOSE
# -------
# A library root may hold TV series, collections of movie folders, system
# folders or loose videos.  v0.19.1 turned every sub-folder into a movie row
# full of errors.  classify_folder() decides, from the directory listing the
# scan already made, whether a folder is a movie (a row) or is ignored (listed
# in the "Ignored folders" report with its reason).  The Series tab (F2) will
# reuse it.
#
# RULES (like settings_model.py / naming_catalog.py): pure data and pure
# helpers — no I/O, no tkinter, no logging.  The only disk access is the
# optional peek(path) callback, called for folders without a video at their
# top level, at most PEEK_MAX sub-folders, stopping at the first hit.
#
# The listing passed in is duck-typed (the main script's _FolderListing):
#   .path, .files {lower: (name, path, size, mtime)}, .dirs {lower: path},
#   .error (None or the OSError text).
# =============================================================================

import re

import naming_catalog as _nc
import mc_i18n as _i18n                                           ### NEW v0.20.0 UI1d — the shown words (pure) ###

VIDEO_EXTS = {'.mkv', '.mp4', '.avi', '.m4v', '.wmv', '.mov', '.flv',      # = the main script's
              '.ts', '.m2ts', '.mpg', '.mpeg', '.divx', '.ogm', '.webm'}     # VIDEO_EXTENSIONS
PEEK_MAX = 20

SYSTEM_NAMES = {"$recycle.bin", "system volume information", "@eadir", ".@__thumb", "#recycle",
                "#snapshot", ".appledouble", "lost+found", ".trashes",
                "_discard (mediaclinic)"}                       # v0.20.3 DF1: Move to Discard Folder (discard_folder.DISCARD_NAME)
SEASON_RE = re.compile(r"^(?:season|saison|staffel|temporada|series)[ ._-]*\d{1,3}$|^s\d{1,2}$|^specials$", re.I)
EPISODE_RE = re.compile(r"(?:^|[^a-z0-9])s\d{1,2}[ ._-]?e\d{1,3}(?:e\d{1,3})*(?![0-9])"
                        r"|(?:^|[^0-9a-z])\d{1,2}x\d{2,3}(?![0-9])", re.I)
SERIES_FILES = ("tvshow.nfo", "series.xml")
DISC_DIRS = ("video_ts", "bdmv")
DISC_FILES = ("video_ts.ifo", "index.bdmv")

# Kinds, in the order of the report (rule order a–i of the plan, B53)
KINDS = ("series", "container", "loose_videos", "no_media", "unreadable", "system", "metadata_only")
IGNORED_KINDS = ("series", "container", "loose_videos", "no_media", "unreadable", "system")
KIND_LABEL = {
    "series":        "TV series",
    "container":     "Too deep (folders of folders)",   # v0.20.0 RD4: folders of folders are searched since v0.19.6 TR5
    "loose_videos":  "Several videos",
    "no_media":      "No media",
    "unreadable":    "Could not be read",
    "system":        "System",
    "metadata_only": "Metadata without video (kept)",
}
KIND_REASON = {
    "series":        "TV series (MediaClinic handles movies; the Series tab is planned)",
    "container":     "Holds other movie folders that were not searched (too deep below the library)",   # v0.20.0 RD4
    "loose_videos":  "Several separate videos, not one movie — give each movie its own folder",
    "no_media":      "No video, NFO or XML",
    "unreadable":    "Could not be read",
    "system":        "System / hidden folder",
    "metadata_only": "NFO/XML but no video — kept in the table (Missing video file)",
}
KIND_GROUP = {      # group headings of the TXT export
    "series":        "TV series ({n}) — MediaClinic handles movies; the Series tab is planned",
    "container":     "Folders of folders not searched ({n}) — too deep below the library",   # v0.20.0 RD4
    "loose_videos":  "Several separate videos ({n}) — give each movie its own folder",
    "no_media":      "No video, NFO or XML ({n})",
    "unreadable":    "Could not be read ({n})",
    "system":        "System / hidden folders ({n})",
    "metadata_only": "Metadata without video ({n}) — kept in the table",
}
ROOT_VIDEOS_GROUP = "Videos directly in the library folder, not in their own folder ({n})"
_COUNT_WORD = {     # the counts line: "21 TV series · 9 holding other folders …"
    "series":        "{n} TV series",
    "container":     "{n} too deep to search",                      # v0.20.0 RD4
    "loose_videos":  "{n} with several separate videos",
    "no_media":      "{n} with no video, NFO or XML",
    "unreadable":    "{n} could not be read",
    "system":        "{n} system folder{s}",
}


_EN_REASON = dict(KIND_REASON)                                    ### NEW v0.20.0 UI1d — the stored (English) reasons ###
_TOO_DEEP_RE = re.compile(r"^Too deep: this folder is (\d+) levels below the library .* down to (\d+) levels")


def relabel():                                                   ### NEW v0.20.0 UI1d ###
    """The shown words in the interface language.  KIND_REASON stays English: it is stored with every item
    (last_ignored.json) and shown through shown_reason()."""
    for k in KIND_LABEL:
        KIND_LABEL[k] = _i18n.t("ig.label." + k)
    for k in KIND_GROUP:
        KIND_GROUP[k] = _i18n.t("ig.group." + k)
    globals()["ROOT_VIDEOS_GROUP"] = _i18n.t("ig.group.root_videos")


def shown_reason(reason, kind=None):                            ### NEW v0.20.0 UI1d ###
    """A stored (English) reason in the interface language; an unknown text is shown as stored."""
    if not reason:
        return ""
    for k, v in _EN_REASON.items():
        if reason == v:
            return _i18n.t("ig.reason." + k)
    m = _TOO_DEEP_RE.match(reason)
    if m:
        return _i18n.t("ig.too_deep", level=m.group(1), max=m.group(2))
    return reason


def _count_part(k, n):                                          ### NEW v0.20.0 UI1d ###
    key = "ig.count." + k
    return _i18n.tn(key, n, as_text=_fmt_n(n)) if isinstance(_i18n.EN.get(key), dict) else _i18n.t(key, n=_fmt_n(n))


def _ext(name):
    i = name.rfind(".")
    return name[i:].lower() if i > 0 else ""


def _stem(name):
    i = name.rfind(".")
    return name[:i] if i > 0 else name


def _base(path):
    return re.split(r"[\\/]", path.rstrip("\\/"))[-1]


def is_disc(files, dirs):
    """DVD / Blu-ray structure (B23) from the names alone."""
    return any(d in dirs for d in DISC_DIRS) or any(f in files for f in DISC_FILES)


def _is_movie_nfo_name(lower, folder_l, video_stems_l):
    return lower == "movie.nfo" or lower == f"{folder_l}.nfo" or any(lower == f"{v}.nfo" for v in video_stems_l)


def classify_folder(listing, peek=None, nfo_root=None, video_exts=None):
    """(kind, reason, detail) for one library sub-folder.

    kind: "movie" / "metadata_only" (both stay table rows) or one of
    IGNORED_KINDS.  peek(path) → a listing of a sub-folder (or None);
    nfo_root(path) → the root tag of an NFO ("movie", "tvshow" …) or None
    when unknown.  Both are optional; without them the classifier uses
    names only."""
    vx = video_exts or VIDEO_EXTS
    name = _base(listing.path)
    nl = name.lower()
    files = listing.files
    dirs = listing.dirs
    # a. system / hidden
    if nl in SYSTEM_NAMES or nl.startswith("."):
        return "system", KIND_REASON["system"], ""
    # b. unreadable
    err = getattr(listing, "error", None)
    if err:
        return "unreadable", f"Could not be read: {err}", ""
    videos = [(f[0], f[2]) for f in files.values() if _ext(f[0]) in vx]
    disc = is_disc(files, dirs)
    v_stems = [_stem(v[0]).lower() for v in videos]
    # series evidence (names only; used by c and d)
    ev = []
    for sf in SERIES_FILES:
        if sf in files:
            ev.append(files[sf][0])
    seasons = [d for d in dirs if SEASON_RE.match(_base(dirs[d]))]
    if seasons:
        ev.append(f"{len(seasons)} season folder{'s' if len(seasons) != 1 else ''}")
    episodes = [v for v in videos if EPISODE_RE.search(_stem(v[0]))]
    if len(episodes) >= 2:
        ev.append(f"{len(episodes)} episode files")
    # c. movie metadata always wins.  A "<folder>.nfo" / "<video>.nfo" is
    # opened (nfo_root) only when the folder also looks like a series — a
    # normal movie folder costs no extra file read.
    meta = []
    for low, f in files.items():
        if low == "movie.xml":
            meta.append(f[0])
        elif _ext(low) == ".nfo" and _is_movie_nfo_name(low, nl, v_stems):
            root = nfo_root(f[1]) if (nfo_root and ev and low != "movie.nfo") else None
            if root in (None, "movie"):
                meta.append(f[0])
    if meta:
        if not videos and not disc:
            return "metadata_only", KIND_REASON["metadata_only"], ", ".join(sorted(meta))
        return "movie", "", ""
    # d. TV series
    if ev:
        return "series", KIND_REASON["series"], " · ".join(ev)
    nfos_xml = [f[0] for f in files.values() if _ext(f[0]) in (".nfo", ".xml")]
    # e. container of other movie / series folders
    if not videos and not disc and peek is not None and dirs:
        subs = sorted((d for d in dirs if d not in _nc.EXTRA_FOLDERS and d != _nc.SUBS_DIR
                       and d not in SYSTEM_NAMES and not d.startswith(".")),
                      key=lambda d: d)
        hit = False
        for d in subs[:PEEK_MAX]:
            sub = peek(dirs[d])
            if sub is None:
                continue
            sf = sub.files
            if (any(_ext(f[0]) in vx for f in sf.values())
                    or any(_ext(k) == ".nfo" for k in sf) or "movie.xml" in sf
                    or is_disc(sf, sub.dirs) or any(SEASON_RE.match(_base(p)) for p in sub.dirs.values())
                    or (sub.dirs and not sf)):            # v0.19.6 TR5: a folder of folders of folders (Single Movies\HD\<movie>)
                hit = True
                break
        if hit:
            names = [_base(dirs[d]) for d in subs]
            more = " …" if len(names) > 2 else ""
            return "container", KIND_REASON["container"], \
                f"e.g. {', '.join(names[:2])}{more} ({len(dirs)} sub-folder{'s' if len(dirs) != 1 else ''})"
    # f / g. videos
    if videos or disc:
        ### MODIFIED v0.20.3 F6 (the user, 2026-12-01: "2 or more") — a folder of several movies is no longer
        # ignored ("loose_videos", 3+ videos): each movie in it gets its own row (shared_folder.plan). The kind
        # stays in KINDS for the Ignored Folders lists saved by older versions.
        return "movie", "", ""
    # h. NFO / XML without a video (not named like a movie NFO): kept as a row
    if nfos_xml:
        return "metadata_only", KIND_REASON["metadata_only"], ", ".join(sorted(nfos_xml)[:3])
    # i. nothing a media server uses
    if not files:
        return "no_media", KIND_REASON["no_media"], "empty"
    exts = []
    for f in sorted(files.values()):
        e = _ext(f[0]) or "(no extension)"
        if e not in exts:
            exts.append(e)
    return "no_media", KIND_REASON["no_media"], \
        f"{len(files)} file{'s' if len(files) != 1 else ''}: {', '.join(exts[:4])}{' …' if len(exts) > 4 else ''}"


# ── Report text ───────────────────────────────────────────────────────────────

def _fmt_n(n):
    return _i18n.num(n)                                          # v0.20.0 UI1d: 1,204 / 1.204


def counts_by_kind(items):
    out = {}
    for it in items:
        out[it["kind"]] = out.get(it["kind"], 0) + 1
    return out


def summary_line(n_movies, items):
    """'Scan finished: 1,204 movies. 37 folders were not added: 21 TV series · …'"""
    c = counts_by_kind(items)
    n_ign = sum(v for k, v in c.items() if k in IGNORED_KINDS)
    head = _i18n.tn("ig.finished", n_movies, as_text=_fmt_n(n_movies))             # v0.20.0 UI1d
    if n_ign:
        parts = [_count_part(k, c[k]) for k in IGNORED_KINDS if c.get(k)]
        head += _i18n.tn("ig.not_added", n_ign, as_text=_fmt_n(n_ign)) + " · ".join(parts) + "."
    else:
        head += _i18n.t("ig.every_added")
    if c.get("metadata_only"):
        n = c["metadata_only"]
        head += _i18n.tn("ig.meta_rows", n, as_text=_fmt_n(n))
    return head


def hint_line(items, root_videos=None, roots_all_ignored=()):
    """One hint when one kind dominates (more than half of the ignored folders)."""
    if roots_all_ignored:
        return _i18n.t("ig.hint_single")
    c = counts_by_kind([i for i in items if i["kind"] in IGNORED_KINDS and i["kind"] != "system"])
    total = sum(c.values())
    if not total:
        return ""
    k, n = max(c.items(), key=lambda t: t[1])
    if n * 2 <= total:
        return ""
    return _i18n.t("ig.hint." + k) if k in ("series", "container", "loose_videos", "no_media", "unreadable") else ""   # v0.20.0 UI1d


def report_text(data, app_version="", movies=0, kept=()):
    """The TXT export / Copy all text (lines, CRLF added by the writer).
    data: {"scan_date", "scan_kind", "libraries", "items": [...], "root_videos": {root: [names]}}
    kept: the "metadata without video" items (rows in the table)."""
    items = [i for i in data.get("items", []) if i["kind"] in IGNORED_KINDS]
    kept = list(kept)
    lines = [_i18n.t("ig.rep_title", version=app_version).replace("  ", " "),          # v0.20.0 UI1d
             _i18n.t("ig.rep_scan", date=data.get("scan_date", ""), kind=data.get("scan_kind", "Scan"),
                     libs="; ".join(data.get("libraries", []))),
             _i18n.t("ig.rep_counts", movies=_fmt_n(movies), folders=_fmt_n(len(items))), ""]
    for k in IGNORED_KINDS:
        grp = sorted((i for i in items if i["kind"] == k), key=lambda i: i["path"].lower())
        if not grp:
            continue
        lines.append(KIND_GROUP[k].format(n=_fmt_n(len(grp))))
        for i in grp:
            lines.append(f"  {i['path']}" + (f"    {i['detail']}" if i.get("detail") else "")
                         + (f"    ({shown_reason(i['reason'], k)})" if k in ("unreadable", "container") and i.get("reason") else ""))   # RD4
        lines.append("")
    rv = [(root, n) for root, names in sorted((data.get("root_videos") or {}).items()) for n in sorted(names)]
    if rv:
        lines.append(ROOT_VIDEOS_GROUP.format(n=_fmt_n(len(rv))))
        for root, n in rv:
            lines.append(f"  {root.rstrip(chr(92) + '/')}{chr(92)}{n}")
        lines.append("")
    if kept:
        lines.append(KIND_GROUP["metadata_only"].format(n=_fmt_n(len(kept))))
        for i in sorted(kept, key=lambda i: i["path"].lower()):
            lines.append(f"  {i['path']}" + (f"    {i['detail']}" if i.get("detail") else ""))
        lines.append("")
    return lines


def merge_items(old, new, scanned_roots, key=lambda p: p.lower()):
    """Ignored items after a scan of *scanned_roots*: the other libraries'
    items are kept, the scanned ones replaced (like _kept_rows)."""
    on = {key(r) for r in scanned_roots}
    return [i for i in old if key(i.get("library_root", "")) not in on] + list(new)
