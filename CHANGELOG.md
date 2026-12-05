# Changelog

All notable changes to MediaClinic. Dates are release dates. Earlier versions are kept as complete files in `archive/versions/`; their notes are in the `CHANGELOG` block at the top of `mediaclinic.py`.

## v0.20.3 — 2026-12-05

Windows build, Linux build and source. The reports of the v0.20.2 testers (posters, exceptions, discarding movies, several movies in one folder) and smaller fixes.

### Testers' reports
- **Fetch Poster/Folder no longer replaces your poster by surprise** (a tester on Emby / Synology): opened from
  "folder.jpg missing" it wrote the chosen image as the poster too. Now a **Save as** choice — *folder.jpg only*,
  *Poster only*, *Poster and folder.jpg* — starts on *folder.jpg only* in that case; the Fetch Complete message lists
  only the files written and says which were not changed.
- **The picker:** a click selects an image ("✓ Selected"), one **Save** button says what it will do ("Save #2 as
  folder.jpg"), a double-click saves at once; the captions are 9–10 pt on two lines; the online image the same size as
  your current file is tagged **Now**. Fetch Fanart works the same; Fetch Backdrops has the larger captions.
- **The Fix lines for "folder.jpg missing"** say what they do: *Copy the poster to folder.jpg* and *Fetch a different
  image for folder.jpg…* (it said "folder.jpg differs from the poster" for a missing file).
- **Accept Issues for This Movie…** (right-click): one movie as an exception to a rule ("below 720p: no better copy
  exists"); the rule stays on for every other movie; Tools → **Accepted Exceptions…** lists them, Remove undoes;
  the panel shows them in grey.
- **Move to Discard Folder…** (right-click): the movies you want to delete are moved — not deleted — into
  `_Discard (MediaClinic)` inside their library (a rename on the same drive or share; no Recycle Bin needed on a NAS).
  The folder gets `.nomedia`, `.ignore` and `.plexignore`, so Kodi, Infuse, Jellyfin, Emby and Plex skip it, and
  MediaClinic's scans skip it too. You check it and delete it in Explorer; until then Undo moves a movie back.
  Tools → **Open Discard Folder**.
- **Several movies in one folder** (tester report TR6): each movie now gets its own row, read from the files named
  after its video (`<video>.nfo`, `<video>-poster.jpg`, `<video>.en.srt` — Kodi's names when movies share a folder).
  A stack inside such a folder (cd1 / cd2) stays one movie. `movie.nfo`, `poster.jpg`, `folder.jpg` or `movie.xml`
  there belong to no movie: a new warning lists them (Settings → Health Rules can turn it off), and the folder image,
  movie.xml, folder name and backdrop rules are off for these movies. **Read only in this version:** the fixes,
  Auto Repair, Rename and Move to Discard Folder skip them (greyed with "not yet"); the next version writes. A
  folder of 3 or more videos was ignored before, and one of 2 was one row with "Multiple video files": the next
  Quick Scan reads such folders again.
- **Several NFO files:** a Fix keeps the NFO in use and deletes the others after showing both (size, same or different
  content; backup, Undo). A new rule, off by default, finds NFOs no program reads (a release group's file).
- **Biography** is in the standard genre list (TMDB's movie genres plus Biography). "Biopic", "bio" and Biography in
  other languages count as Biography while it is in your list, else History as before. A list you never changed gets it
  once; a list you changed stays as it is. The Genres button reads "Reset to defaults".
- **Network errors say the real cause:** an address that cannot be looked up (DNS: a blocker such as Pi-hole or
  AdGuard, a VPN), a certificate problem, a refused or cut-off connection, a proxy, no network — instead of "No internet
  connection" for every case (a tester's OMDb key check). The technical reason goes to the log.
- **The panel's poster on a slow NAS:** after 10 s it says "slow to load (click to retry)" and still shows the poster
  when it arrives; a JPEG is decoded at a reduced size. "(0 votes)" is no longer shown next to a rating without votes.
- The update window's heading lost a character the font did not have (a box).

### Under the hood
- The backup size cleanup can remove a backup run that holds a read-only copy (it failed with "Access is denied" and the
  backups grew past their limit).
- The self-test and the settings harness remove their temporary folders (read-only files too) and old leftovers; their
  speed checks measure the best of three runs with the garbage collector paused, against this PC's own speed.
- New pure modules with their tests: `artwork_pick.py`, `nfo_extra.py`, `rule_exceptions.py`, `discard_folder.py`,
  `shared_folder.py` (F6: the movies of a shared folder and the files each one owns).
- A movie in a folder of several movies has an item key `<folder>|<video>`; a movie in its own folder keeps the
  folder as its key, so the results cache, the accepted exceptions and the marks are unchanged.

## v0.20.2 — 2026-11-26

Windows build and source. Four new tools, the reports of the v0.20.1 testers (an Emby user, a NAS that was off), the
Linux start-up crash, and a full code audit.

### Added
- **Rename Folder and Files** (right-click → Metadata, or *Tools → NFO & File Names → Rename Movie Folders and Files —
  All Movies*): the movie folder from a pattern — Title (Year), with the IMDb or TMDB ID, or your own — and the NFO,
  images, subtitles, parts and versions named after the video follow. Pattern 5 puts `[tmdb-N]` in the name, which
  Jellyfin, Emby and Plex all read (tested on the three servers). The preview says what each ticked program does with
  the watched state (Kodi: export it first). Nothing is copied; Undo renames back. A folder with several movies, a
  name already taken, or an ID that differs between the NFO and `movie.xml` is skipped with the reason.
- **Certifications** (right-click → Metadata → *Certifications…*, *Tools → Ratings & Genres → Apply My Certification
  Settings — All Movies…*): your countries in order and a maximum (*Settings → Ratings*); every rating tag your files
  have is written in its own style (`<mpaa>` one value); TMDB and OMDb fill what the files lack, the US rating as a
  fallback. With nothing online the tag stays blank and you are told; a value only from a country you did not choose
  asks keep / blank. A health rule in the Tight preset.
- **set.nfo editor** for Kodi 22 and later (*Create / Edit set.nfo…* in the collection panel, the right-click menu and
  *Tools → Collections*): title (locked to the collection name Kodi matches), original title and overview; other tags
  are kept; the folder of your own collection is made first. Backup and Undo.
- **Collection Gaps** (*Tools → Collections*): for each TMDB collection, the released movies your library lacks and the
  announced ones, "You have N of M", and the collections it could not check with the reason. Fixes in the report: add
  a movie you have to the collection, move it from another one, or write the TMDB ID and collection to a movie found by
  title (both films shown first). "I don't want this one" with an ignore list; save as .txt.
- **Help → Copy Diagnostic Info…**: a short report for a bug report (version, system, preset, programs, counts, the
  last warnings and errors) without paths, movie names, keys or e-mail addresses.

### Changed
- **Watchable in your languages:** the language check now asks one question — can you watch the movie? It is OK
  with an audio track **or** subtitles (in the folder, inside the video, or marked hard-coded) in **any** of your
  languages: the main one (*Settings → Language*, also the TMDB language) and every language you add with
  **+ and another language** (30 to choose from). On in the Tight preset. An audio track without a language tag
  gets its own warning, "Audio language not tagged". The rules "always an audio track in" and "always a subtitle
  in" stay as stricter options, off in every preset: a Portuguese film with Portuguese audio is no longer flagged
  for missing Portuguese subtitles. If your rules were the old Tight, they become the new Tight once; rules you
  changed by hand stay as they are.
- **Hard-coded subtitles…** is offered only when the movie has no audio in that language.
- **Emby and Jellyfin** (a tester's report): theme videos in `backdrops\` count as backdrops when Emby or Jellyfin is
  ticked, and the main fanart counts as one backdrop. "Actors have no photos" only with Kodi ticked. The votes rules are
  off when only Emby, Jellyfin or Plex is ticked (none of them shows votes), and Auto Repair no longer plans a votes
  fix there. The collection artwork rule only with Kodi (or no program) ticked.
- **New users start with the Medium preset** (it was Tight). Your own preset stays.
- **No program ticked:** Start or Save with nothing ticked asks first ("Tick my programs" / "Start anyway"); with
  nothing ticked every rule runs, the Kodi-only ones too. If you have nothing ticked, the programs window opens once
  more after the update.
- **An offline library is shown in grey**, and the messages say in plain words to check the drive or NAS, that nothing
  changed and that the last scan is shown.
- The **Votes** column reads Kodi's `<ratings>` block first.
- In Portuguese or Spanish, the article option of the renamer moves the local article only in a translated title.
- The Help has "New in v0.20.2" and sections for the new tools, in all three languages.

### Fixed
- **Linux:** the app crashed at start on Ubuntu 22.04 (Tk before 8.6.13 with a colour emoji font). Colour fonts are now
  skipped there; emoji without a black-and-white font show as boxes (install `fonts-symbola`).
- **Scans:** a cancelled or crashed Full Scan keeps the movies it did not reach; a letter folder (`A\`, `B\` …) that
  cannot be read for a moment keeps its movies, in Full and Quick Scan; a scan that finds nothing is saved (the old
  rows came back at the next start); a library removed while a scan ran came back (now refused during a scan); the
  table no longer freezes between the scan phases, and a filter typed during a scan no longer shows movies twice;
  Quick Scan lists the folders in parallel.
- **Undo:** a file the run created is removed also after a later folder rename; Undo never makes a movie folder again
  that was renamed or moved outside MediaClinic (one clear message instead); only one restore runs at a time.
- **Writes:** two actions on the same movie no longer share one temporary file; a write that would leave an NFO that no
  longer parses writes nothing and says so; a Turkish "İ" no longer moves an inserted rating block; Fix Wrong IDs reads
  both files before it writes (a `movie.xml` that is not UTF-8 left the NFO changed alone); a fix that fails half-way
  refreshes the movie's row; Title Sync and Search Sources write in the background, so the window keeps drawing on a
  sleeping NAS.
- A Kodi "combination NFO" (the XML, then IMDb / TMDB link lines) is no longer "corrupt" and can be written.
- An ID that differs between the NFO and `movie.xml` never goes into a folder name.
- The HTML export replaces only its own `<name>_images` folder (a folder of yours is never deleted).
- Closing the app stops Auto Repair and the other runs at once; the results are saved first. Installing an update
  closes the old window without questions.
- The lists "not a duplicate", "not in a collection" and the Collection Gaps ignore list are never overwritten after a
  read that failed (another program held the file).
- Fetch Poster removes an old `folder.png` only when the new `folder.jpg` was written.
- The "Update (with FFprobe)" entry of an issue menu probes only that issue's movies.
- Small fixes: a two-step rename that fails puts the old name back; Pause → Resume keeps the estimate right; the actor /
  extra-artwork renames wait for a running scan; the Actors column sorts by state; Replace All Backdrops honours "Only
  this language"; no "No actor information" with `movie.xml` only.

### Build
- Compiled with Nuitka. Self-test about 1,900 checks; 76 unit tests; CI on Python 3.10 and 3.12, and the Linux build
  on Ubuntu 22.04 and 24.04.

## v0.20.1 — 2026-11-21

Windows build and source. What the testers of v0.20.0 asked for: better tools for posters and IDs, a grouped Tools
menu, and warnings that say what to do.

### Added
- **Fix Wrong IMDb / TMDB IDs:** a TMDB number in an IMDb field (Emby and FileBot write this) is now ONE warning that
  names the right ID ("IMDb field holds the TMDB number (27759) — the IMDb ID is tt0056800"). Its fix replaces only
  the wrong values in the tags the file already has; the right ID comes from the same file (Emby's `<imdb id="tt…">`
  line) or from TMDB. For one movie, a selection or all movies (*Tools → IDs*).
- **Add `<uniqueid>` for Kodi** as its own tool (*Tools → IDs*, right-click, the warning's Fix): it adds only the
  `<uniqueid>` lines and nothing else.
- **Fix one issue — All Movies:** run one automatic fix on every movie that needs it. **Auto Repair** has a tick box per step.
- **Tools menu in groups:** Reports, IDs, Ratings & Genres, Collections, NFO & File Names, Artwork.
- **Posters:** *Replace Low-Resolution Posters* (also corrupt ones) with the best online poster, *Review Posters One by
  One* (use an online poster, fix the proportions or upscale, movie by movie, one Undo), and an **artwork language**
  setting (*Settings → Images & Artwork*: prefer or only your language; backdrops without text first). The bulk image
  fix explains what it skipped and can use the AI upscaler. After a change, a note says how each program shows the new image.
- **Keyboard shortcuts** for the everyday actions (Alt+P fetch poster, Alt+I fix image, F3 next problem, Ctrl+Z undo the
  last run …) and a **Shortcuts** tab in the Help.
- **Actor photos for Kodi:** an Actors column, *Download Actor Photos* into `.actors`, *Rename actor photos for Kodi*.
- **Extra art** column (clear logo, clear art, disc art, banner, landscape, keyart; information only), *Rename extra
  artwork for Kodi*, *Convert extrafanart → fanart1, 2…*.
- **set.nfo** for Kodi collections: checked, written with each new collection folder, and *Check / Write set.nfo*
  (*Tools → Collections*, or the button in a collection's panel).
- **HTML export, new page:** five layouts (table with posters, poster wall, shelves, catalogue, checklist), six themes,
  light / dark, search, filters, a detail view, "What should we watch?", media flags, a phone layout and printing.
  Images inside the file, in a folder next to it, as online links, or none. Paths are private columns (off for HTML).
- Bulk tools can be **paused** and resumed.
- **Activity indicator:** while the app writes or reads files again, a ring turns on the poster of the movie or
  collection it works on, a thin bar moves above the table and the status bar says what it does; then ✓ Done, or
  ! Not done with the reason. The panel's buttons are grey meanwhile.
- **Refresh Collection** in a collection's panel and right-click menu, and a **Fix** button beside the set.nfo warning.

### Changed
- **Every warning leads to a fix that can solve it.** No Fix entry opens a report any more; existing tools are offered
  by name (Convert movie.xml → NFO, Normalize Genres, Fill Genres / Year from TMDB, Update with FFprobe, Replace
  Low-Resolution Posters); warnings say what to do; entries that need one movie are greyed for several.
- **Verify IMDb/TMDB IDs** has a result of its own for a wrong value in a field (it used to say OK), its Fix writes the
  right ID, and a greyed Fix says why. A bad Verify result is shown as a warning on the movie.
- **New default: ID tags written in the NFO = `<uniqueid>` only** (no `<id>` / `<id moviedb>` lines, no empty
  placeholder tags). If you saved Settings in v0.20.0 your stored choice stays: change it in *Settings → Health Rules → NFO*.
- TMDB posters are listed in the artwork language first (they were sorted by size only).
- The clear logo / disc art rule of v0.20.0 is gone: extra artwork is information, never a warning.
- The Help is restructured in all three languages (shorter paragraphs, tables, steps) and has "New in v0.20.1".
- **The Auto Repair line says what it does:** "Fix all 3 at once" or "Fix 3 of 5 at once" with the fixes named; it
  is not listed when it would only repeat the one fix shown (it said "Auto Repair can fix more" even then).
- **Text breaks to the window's width** in every window, also when you make the window smaller; report and preview
  windows wrap long lines.

### Fixed
- **Check for Updates** opened from *Help → About* did not react to any button, also not Close.
- **Start-up on a NAS:** after an update the list is shown at once; the movies saved by the older version are read again
  in the background (it looked frozen while the drives spun up).
- **Closing the app** stops every running scan, tool and FFprobe and ends the program, so no connection to a network
  share stays open.
- The `<uniqueid>` step no longer writes `<id moviedb>` or empty placeholder tags into the NFO, and is about five times faster.
- The Health report's "Most common issues" list was English in Portuguese and Spanish.
- An actor name that ends with a dot ("Robert Downey Jr.") gets the file name Kodi looks for.
- A pre-release review: 40 smaller fixes (see `CHECKUP_v0.20.1` in the project notes).
- **Cancel in the "service is not answering" window** now stops Fix one issue, Replace Low-Resolution Posters and
  Download Actor Photos, and the end message says which service stopped answering.
- **set.nfo:** a file with no overview is flagged only when the app has a text to write; a set.nfo of your own keeps
  its line endings, and one that is not UTF-8 is left as it is.
- **Shortcuts** (F3, Alt+P, Ctrl+C …) work right after you pick a library in the library filter.
- **Export window:** the Path / Folder Name / Library ticks are remembered separately for HTML and for the other formats.
- **Backup History** does not restore while a poster review is open.
- **Help:** the topics in the contents list start in one column ("Settings" and "About" sat further right).
- The panel on the right says "No movie selected" from the start (it was empty until the first click).
- **Fix Collection now writes the collection's set.nfo** (it wrote only the names, and a second Fix said "Nothing to
  change" while set.nfo was missing); after a rename the collection folder is read again, so the panel shows the new
  state; a set.nfo that is already there is filled, never overwritten.

### Build
- Compiled with Nuitka. Self-test about 1,810 checks; 46 unit tests for the new modules; CI on Python 3.10 and 3.12.
- The Actors and Extra art columns fill at the next **Full Scan**.

## v0.20.0 — 2026-11-17

Windows build and source. Three interface languages, the programs that play your movies, and what the Reddit testers
of v0.19.6 found.

### Added
- **Interface language:** the whole app, including the Help and About, in English, Portuguese (Brazil) and Spanish.
  Until you choose, it follows the Windows display language; *Settings → User Interface → Interface language* changes it
  (*Restart now* applies it). Files, settings, backups and logs are written the same in every language.
- **The programs that play your movies:** tick Kodi, Plex, Jellyfin, Emby, Infuse or MediaBrowser / Media Center Master
  (at the first start, in *Settings → Health Rules*, or per library in *Libraries… → Programs…*). The ticks decide which
  files are checked and the names a fix writes; checks a ticked program does not need are switched off. Based on tests
  with marked files on real Plex, Emby and Jellyfin servers and Infuse on an Apple TV. With only Plex ticked (Plex reads
  no NFO), a pop-up asks once whether to switch the NFO and collection checks off.
- **Rename Files for My Programs** (a file a ticked program does not read, e.g. `movie.nfo` for Infuse) and
  **Convert movie.xml → NFO**, both with a preview, a backup and Undo.
- **First-start window:** one page for the language, your movies folder, your programs, the strictness and FFprobe.
  Existing users see the programs question once.
- **Health presets:** Easy, Medium and Tight set every rule at once; a new user starts with Tight.
- **What Kodi really reads:** an ID only in `<imdbid>` / `<tmdbid>` is reported (Kodi reads `<uniqueid>`) and Auto
  Repair adds the `<uniqueid>`; `<premiered>` counts as the year; a folder's only NFO is read whatever its name;
  multi-part movies (`Movie-CD1.mkv` + `Movie-CD2.mkv` with `Movie.nfo`) find their NFO and artwork and show
  "— Part 1 + Part 2"; new files get Kodi's recommended names (`<video>.nfo`, `<video>-poster.jpg`, `<video>-fanart.jpg`).
- `movie.xml`: the ID and vote tags old programs read (`<IMDbId>`, `<TMDbId>`, `<VoteCount>`) are reported and added by
  Auto Repair.
- *Settings → Health Rules → NFO → ID tags written in the NFO*: every tag style, or `<uniqueid>` only (for hand-trimmed
  NFOs).
- **Remove online artwork links** from NFOs (only for artwork the folder has as files), **Check Genres Against TMDB**,
  **Export → HTML** (one page with filter, sorting and optional poster thumbnails), a rule for missing clear logo and disc
  art (Tight preset), a library can be turned off without removing it, and Kodi's collection folder is set in the
  Libraries window.

### Fixed
- A value that is not an ID in an ID tag (a TMDB number in an IMDb tag) was taken as the ID: it is now reported, Auto
  Repair looks up the right one, *Enter ID* cleans what is typed, and the rows of the TMDB chooser can be clicked.
- A read-only file is named in the error, with *Clear read-only*; *Auto-size Columns* is fast on a large library;
  *Ignored Folders* says why each folder was skipped; *Fix image* fixes a different `folder.jpg` on its own.
- Switching the health mode to NFO + `movie.xml` no longer marks every movie "Missing XML file".
- A pre-build review: ID writers touch only the movie's own tags (an actor's `<tmdbid>` stays), NFOs with a bare `&` or a
  non-UTF-8 header are written, scans and restarts keep the rows of every library, a title starting with `=` is text in
  exports, a settings file saved with a BOM loads, and many texts are translated that were still English.

### Build
- Compiled with Nuitka. VirusTotal: 0 of 70 for the exe. Acceptance tests on the unpacked zip: 120 of 120; self-test
  about 1,700 checks.
- A Linux build workflow (`.github/workflows/linux-build.yml`) builds a Linux binary as a test artifact; it is not
  published as a download yet.

## v0.19.6 — 2026-11-13

Windows build and source. What the first outside testers of v0.19.4 found.

### Added
- **Health mode:** at the first start every user is asked "Which program plays your movies?", with three buttons:
  Kodi, Jellyfin, Emby, Plex, Infuse… (NFO only; `movie.xml` is ignored), the same plus old Windows media centers (NFO and
  `movie.xml`), or only old Windows media centers (`movie.xml` only: the NFO is not read, checked or written). Closing the
  window answers nothing, so it comes back at the next start. It can be changed later in *Settings → Health Rules →
  Health mode*. Existing settings are carried over and the question is asked once.
- In NFO-only mode the `.xml` column is hidden and no `movie.xml` rule counts; the Language column uses the NFO's
  `<language>`, else the first audio track. After a scan that found no `movie.xml`, a library can be marked "NFO only".
- `MediaClinic.sh`: starts the app from source on Linux and macOS and says what is missing.

### Changed
- *Settings → Health Rules* is split into General rules (with topic subtitles), NFO rules, `movie.xml` rules and
  NFO-against-`movie.xml` comparisons. Parts the health mode does not use stay visible but are grayed and cannot be
  clicked. The NFO / XML tag tabs are grayed the same way.
- Movie folders inside folders of folders are found (up to five levels) and keep their library; such folders are no
  longer listed as ignored.
- The update is started from a worker thread, so the window stays responsive while the new version starts.
- Results cache schema 4: rows are read once more on the first start.

### Fixed
- **Sync Ratings** skipped movies that had an IMDb ID but no TMDB ID: TMDB is now asked by the IMDb ID. The end message
  names the movies that were skipped and why.
- **Linux** (checked on Ubuntu under WSL): column headings and Settings tabs were cut off by the wider Linux font; files
  and folders open with `xdg-open`, with a clear message when it is missing.

### Build
- Compiled with Nuitka, as build 3 of v0.19.5. VirusTotal: 0 of 71 for the exe. Acceptance tests on the unpacked zip:
  80 of 80; self-test 1,520 checks.

## v0.19.5 — 2026-11-07

Windows build and source. A fix release: a review of every feature (113 findings, the approved ones fixed), tag
handling checked against what Kodi, Jellyfin, Emby and Plex read, the remaining freeze questions, and reliable tests.

### Fixed
- **Files stay valid:** empty and CDATA tags are filled in place, one-line NFO files stay valid, nothing is added to a file
  that is not XML, a result that does not parse is refused, and backslashes in values are no longer damaged.
- **Ratings:** Sync Ratings writes a value under its own source's name (a TMDB rating is no longer stored as `imdb`), and
  the table shows the rating Kodi really shows.
- **Language OK** counts only audio and subtitle tracks. The NFO / XML metadata language no longer counts, so some movies
  change from Y to N; that is correct. The warning about a missing XML `<Language>` is gone.
- **IDs and dates:** Fix IDs adds `<uniqueid>` and keeps the plain `<id>` first; dates on a day/month PC are read right;
  a new rule compares the year with the premiered date.
- **Codecs:** names of one codec, such as `h264` / `AVC` or `ac3` / `Dolby Digital`, no longer count as a difference.
- **Saves:** a save is retried when another program reads the file at that moment, instead of being lost; a settings file
  held by another program at the start is not replaced by defaults.
- **Collections:** a wrong film's collection is no longer written, and your own collections are never removed or warned
  about.
- **Undo and backdrops:** Replace All Backdrops replaces before it deletes; Undo also removes files a run created; a failed
  step refreshes its row and says what changed.
- **Freezes:** another program's screenshot (`PrintWindow`) can stop Tk's timers until the next window message, so the
  app's watchdog now sends one; a font is cleaned up on the window's thread; a closed window's queued work is dropped.
  FFmpeg no longer keeps running after Done during a download, and a question that timed out no longer opens later.
- Rows saved by an older version are read once more on the first start (results cache schema 3).

### Changed
- Four settings that did nothing are removed (Metadata source, Image Size, Dark Theme, Auto-fit); text in a number box is
  refused; the "16:8" proportion is labelled 3:2, its real ratio; "Fix Image Proportions / Size" has one name everywhere;
  wider default column headings.
- Create Collection Folder: "Replace the existing poster and fanart" is a choice in the preview, off by default.
- `docs/help` is generated from the app's Help (`tools/make_help_docs.py`, 14 pages) and replaces the old v0.14.0 pages.
- Tests: one self-test for Windows and Linux; keyboard and wheel checks no longer need the window focus; fixed waits are
  replaced by waiting for the result. CI uses newer actions and runs every Python version to the end.

### Build 3 (2026-11-07, after the release)
- The exe is compiled with **Nuitka** instead of PyInstaller. Two VirusTotal engines flagged every PyInstaller build with generic
  names, even one with a loader compiled from source; the Nuitka trial scored 0 of 69. Same source and version; the zip is about
  32 MB instead of 20 MB, and the exe about 40 MB.
- Two lines for that build: `_is_frozen()` and the About line also recognise Nuitka's `__compiled__`, so Check for Updates offers
  "Download and install" and About says "Windows exe" as before. One new self-test check.
- README: how to run on Linux and macOS from source, and what the VirusTotal flags were.

## v0.19.4 — 2026-11-04

Windows build and source. Movie collections, a new window layout, a rewritten Help, and a full code review.

### Added
- **Movie collections.** The scan reads each movie's collection from the NFO `<set>` and from `movie.xml`. New: Collection column, **Group by collection** view (one row per collection; it opens with ▸, Enter or a double-click), a collection panel, **Check Collections Online** (TMDB), **Fix / Set / Rename / Join / Remove from Collection**, **Sync Collection** (NFO and `movie.xml`), an Auto Repair step, and the sort preset "By collection name".
- **One name per collection:** English, unless more than half of its movies have their title in another language. Settings → NFO / XML → Collections → **Collection name language** can fix one language instead.
- **Collection Artwork…:** choose the set's poster and fanart from TMDB (pages of 12 posters or 9 fanart images), a TMDB search or the movies' own images. **Create Collection Folder** makes Kodi's movie set information folder with poster and fanart.
- A renamed collection takes its folder along: its images move to the folder of the new name, an image that already exists there goes to `replaced\`, and the empty old folder is removed once no movie uses the old name. Backup History / Undo puts everything back. No folder moves while a library is not loaded.
- **New layout:** app-wide header (Movies / Series, Backup History, Settings, Help, About), Movies toolbar (Tools, Export, •••), a status bar with the FFmpeg / FFprobe switch, and a **panel for the selected movie** (poster, issues with Fix buttons, files, actions; Ctrl+B hides it). Display scaling at 125 % and 150 %.
- **Help rewritten:** 13 topics plus About, with a contents list; the text reflows with the window.

### Fixed
- **Writes and backups:** cleanup keeps this session's runs and the last 14 days, and logs what it removed; Undo never restores over a file whose safety copy failed; downloaded and copied images are checked before they replace a file; Replace All Backdrops downloads first, then swaps; Fetch never overwrites an image Kodi does not read; Undo also covers new images and the folders a run made.
- **Scans:** a crashed Quick Scan keeps the previous rows; closing during a scan keeps the previous rows of unfinished folders; FFprobe data is reused only for the same video; unreadable folders keep their row; a corrupt results cache is kept aside; a scan waits for a running action.
- **Table and panel:** every fix shows at once in the row, its collection row and the panel; a rebuild keeps the selection; Update rereads the NFO and `movie.xml` from the disk, even when a network drive reports an edited file with its old time and size.
- **Rules:** rules and their Fix agree: empty ID tags next to a value are filled, rating 0.0 is synced, and the right collection name without the TMDB ID counts as right. Typed IDs are checked.
- **A random freeze is gone:** the window could lock up for good when a background job started, if Python's garbage collector cleaned up a Tk object in the new thread at that moment. Found by CI on Python 3.10.
- **Responsiveness:** Update on several movies, the Full Scan listing, the backup cleanup, frame extraction and image previews run in the background, and background jobs reach the window through one queue.
- Settings names a wrong value and saves nothing; a collection folder that is not found asks first; update zips are checked part by part.

### Changed
- **Backups now live in `%APPDATA%\MediaMetadataClinic\backup`**, so an update keeps Backup History and Undo. Backups next to the program move there once.
- Labels and messages made consistent ("1 movie", TMDB / IMDb, Title Case).
- A collection row opens with ▸, Enter or a double-click; a click only selects it.

### Build
- One-folder PyInstaller build on Python 3.14 (Tk 9).

## v0.19.3 — 2026-10-23

Source release (no Windows build with this version). Sorting, "not a duplicate" marks, a preview before bulk writes, content checks for NFO/XML, a faster start, and fixes after the first round of tests. The detailed list is in the `CHANGELOG` block at the top of `mediaclinic.py`.

### Added
- **Sort builder** replaces the 37-entry sort list: up to three levels ("Sort by … then by …"), every column plus Health, Number of issues and Date added, a click on a column heading sorts by it (Shift+click adds a level), six built-in presets plus your own (Ctrl+1…9). The sort is kept after scans and restarts. New module `sort_engine.py`.
- **Not a duplicate…** in the right-click menu for a movie flagged as a possible duplicate; the pairs are remembered, listed in the Duplicate Movies Report and managed under Tools. Same title and year with different IMDb IDs is no longer flagged.
- **Make titles the same…**: the title-mismatch warning names both local titles, and one action (right-click, ⚠ Fix issues, Auto Repair) makes the NFO and XML titles equal.
- **Replace All Backdrops**: choose how many backdrops to download; exactly that many are written, highest resolution first, and a failed download is replaced by the next image.
- **Fix image runs in the background**: its own taskbar button, can be minimised, Stop, one fix at a time. The gentle AI upscale uses small tiles at idle priority, and a hung upscaler is stopped. A watchdog writes "UI busy" with every thread's stack to `app.log` when the window stalls for more than 5 seconds.
- **Preview before writing** for Normalize Sources — All, Copy poster → folder (several movies), Sync Ratings — All and the local part of Normalize Genres — All. Closing the preview writes nothing.
- **Content checks of NFO/XML** (Health Rules): IMDb/TMDb ID format, year range, numeric fields, duplicate single tags, empty required tags (off by default), unexpected root element. Auto Repair trims IDs like `tt0133093/` and removes exact duplicate tags.
- **NFO named after the folder** can be fixed: the NFO is renamed to `<video>.nfo` or `movie.nfo` (right-click, Tools → Rename NFOs for Kodi — All Movies with a preview, Auto Repair). Backup first, never over an existing file, Undo restores the old name.
- Subtitles window: **Open on OpenSubtitles.org**; the Subtitles entry also opens for a movie without subtitles.
- **↺ Update View** (sorts and filters the list again) is back at the end of the sort levels.

### Fixed
- A written NFO/XML kept its text but an LF file turned into CRLF on Windows; line endings are now kept.
- Faster start: the last scan is loaded and checked in a worker, and a table of more than 2,000 rows is filled in small steps, so the window paints and answers at once.
- Written NFO/XML/image files are dropped from the read caches at once (same-size edits on a FAT32 / NAS share are seen by the next refresh).
- "Delete the oldest backups automatically" is honoured; the backup size counts sub-folders.
- Fix image can also copy the result to `folder.jpg` / `poster.jpg`; a fix that ends while its window is minimised shows its pop-up.
- ⚠ Fix issues no longer lists "Video quality below minimum" as an image problem.

### Changed
- Code only, no change in behaviour: a shared batch helper for the bulk tools, one tooltip method per column, and the health engine as a list of rule functions.

## v0.19.2 — 2026-10-22

Source release (no Windows build with this version). A hardening release: safer writes, crash logging, a new icon, folders that are not movies, image fixing, naming rules for all four media servers, and update checks. The detailed list is in the `CHANGELOG` block at the top of `mediaclinic.py`.

### Added
- **Rounded app icon** with transparent corners; the main window, every dialog and the taskbar button show it. `tools/make_icon.py` builds the `.ico` files (build-only).
- **Unhandled errors are logged**: every unhandled exception (Tk callback, main thread, worker thread) is written to `logs/app.log`, also in the windowed exe. Help → Open logs folder.
- **Folders that are not movies** (TV series, folders holding other movie folders, several loose videos, no media, system folders) get no row. An "Ignored folders" window after a scan lists them, with filter, sort and export (`folder_classifier.py`).
- **Naming intelligence** (`naming_catalog.py`): every artwork and NFO name that Kodi, Jellyfin, Emby and Plex read is recognised; trailers, samples, extras, stacks (cd1 / part2) and versions are no longer "Multiple video files"; subtitle flags and the `Subs` folder are understood; new rules for several NFO files and for a poster that exists only as `folder.jpg`.
- **Fix image proportions / size** (`image_fix.py`): right-click for one movie (before/after preview, nearest-tier size) or a batch under Tools; backup first. An optional AI upscale downloads a pinned Real-ESRGAN release (size and SHA-256 checked) on request; it is tested once and stays off without a usable GPU.
- **Check for updates** (Help menu and About): asks GitHub for the latest release, optional daily check, "Skip this version". The Windows build can download and install an update (zip checked against its `.sha256`).
- **Right-click menu in two levels**: the movie and its issues, "⚠ Fix issues", Repeat, and the actions grouped in submenus. Shift+F10 or the Menu key open it.
- **Search Sources**: "Write empty ID tags" for movies TMDb does not find. `MEDIACLINIC_BACKUP_DIR` moves the backup folder.
- A dark title bar on every window (a setting) and a dark menu row; a second start brings the open window forward; FFmpeg and FFprobe are also found through the live `PATH` and the usual install folders.
- New health rule for an unescaped `&` in an NFO (warning, on).

### Fixed
- `settings.json` is saved atomically; an unreadable one is kept as `settings.json.corrupt-<date>` and you are told, instead of silently falling back to the defaults.
- An NFO/XML that is not UTF-8 is never rewritten (it used to get replacement characters instead of accents).
- Sync Ratings no longer gives every Kodi `<ratings>` block the chosen source's votes.
- Titles, languages and genres with `&`, `<` or `>` are escaped when written.
- When the backup copy fails, the movie is not changed (before, every tool wrote or deleted anyway).
- Frame extraction can no longer hang or slow the PC down: one FFmpeg runner at background priority, time limits per frame and per run, and Stop kills FFmpeg at once.
- Fetch Backdrops no longer jumps to the top when an image is clicked; the mouse wheel works in the Fetch dialogs and Settings.
- Smaller fixes: a row cached by an older version no longer raises an error, Clear All also empties the saved results, Esc closes view-only windows, Settings asks before discarding changes, and the library counters name the library they show.

### Changed
- "Missing folder image" and "Poster and folder image are different" are off by default (no media server needs them); a one-time migration switches them off for existing users and says so.
- "Delete extrafanart Subfolders — All Movies…" is no longer called "legacy"; the confirmation says which servers use these images, and Cancel is the default.

## v0.19.1 — 2026-10-15

Windows build again (`MediaClinic-0.19.1-win64.zip`), a second image source, frames from the video, Undo for backups, Kodi file names, and many fixes. The detailed list is in the `CHANGELOG` block at the top of `mediaclinic.py`.

### Added
- **fanart.tv** as a second image source in Fetch Poster/Folder, Fetch Fanart, Fetch Backdrops and Replace All Backdrops (TMDb, fanart.tv or both; your own free key, answers cached for 7 days).
- **Frames from movie** in Fetch Fanart and Fetch Backdrops: 10 frames from the video with FFmpeg, black frames replaced, "More frames" for a new set.
- **Backup History / Undo** (Tools menu): every backup folder records what it changed, and a whole run can be restored.
- **Enter ID…** in Search Sources and the TMDb chooser: type an IMDb and/or TMDb ID, check title, year and poster, then apply. An IMDb ID that TMDb does not know can be confirmed on its own.
- **Hard-coded subtitles…** (right-click): mark burned-in subtitle languages; written as tags to NFO and XML and counted by the subtitle rules. There is no automatic detection.
- **Kodi file names**: artwork and NFO are found under every name Kodi uses (`<video>-poster.jpg`, `.png`, `.tbn`, `movie.nfo`, extra fanart), and new files are written in the folder's style. DVD and Blu-ray folders count as one movie.
- Kodi `<uniqueid>` tags are read and kept in sync.
- Normalize Genres can fetch genres from TMDb (then OMDb) for movies that have none, after a preview.
- Health rules for movies with only one ID source or none (error, warning or off), and for Kodi naming.
- A prompt to scan after the library list changes; *Remove from list* for a movie whose folder is gone.
- One TMDb/OMDb client with rate limits, retries and clear messages (limit reached, invalid key, offline); a service that keeps failing is paused and the pause survives a restart. API keys are redacted from the log.
- Progress window with Cancel for every batch tool from 3 movies up; the status bar shows how many movies are selected.

### Fixed
- **Replace All Backdrops**: the backup before deleting the old backdrops silently failed since v0.18.3. The backup now works, a failed backup stops the run before anything is deleted, and the tool shows how many backdrops you have and how many TMDb offers before it starts.
- Genres are read from the NFO with the XML as fallback, and differences between the two are reported.
- NFO/XML errors: every error in the file is listed with its exact line and tag name.
- An audio track that FFprobe reports as undefined takes its language from the NFO or XML.
- Library paths are always shown and stored in Windows style.
- A movie whose folder was deleted is removed from the table on Update.
- Double-click on a broken NFO/XML opens it in the editor; Shift+PageUp/PageDown/Home/End extend the selection.
- Search Sources shows the film behind the current ID even when the title search finds nothing.

### Changed
- FFprobe runs once per video (was four times) and the result is cached, so an unchanged library is not probed again.
- Help: the Version History tab is gone (the history is in this file); new *Scans & Libraries* tab; all texts rewritten for v0.19.x.
- Self-test `tests/selftest_v0_19_1.py` with about 660 checks (was about 285). Five path checks that expect Windows-style paths run on Windows only. CI also runs `tests/settings_test_harness.py`.
- The Windows exe has its own icon.

## v0.19.0 — 2026-10-13

Several libraries in one table, online checks of IMDb/TMDb IDs, an Auto Repair tool, and a clearer image status. Published as source only; the next Windows build comes with v0.19.1.

### Added
- **Several library folders**: *Libraries…* dialog, a library filter next to *Browse…* (it also limits Full and Quick Scan), one combined table with an optional *Library* column, duplicate detection across libraries, and a *Library* export field. A library that cannot be reached keeps its cached rows, is skipped by scans and shown as offline. The old single folder setting is migrated.
- **Verify IMDb/TMDb IDs** (*Tools → All Movies*, or right-click one movie or a selection): looks each film up on TMDb and compares title (any TMDb title or translation, accent-insensitive) and year (±1). Results (OK, different films, another film, not found, NFO/XML disagree, no IDs) appear in a sortable report you can save as .txt or .csv; the result is kept on the row and shown in the Source tooltip. Requests are limited to 40 per 10 seconds.
- **Auto Repair** (right-click, or *Tools → All Movies* with a dry-run preview): IDs (exact title and year applied automatically, otherwise a chooser with thumbnails), conflicting and partial IDs, ratings, genre normalisation (custom genres kept), genres and year from a verified TMDb ID, NFO/XML title copy and the XML language tag. Artwork is never touched. A backup is made before the first write, and a per-movie summary (fixed, skipped, still failing) can be saved.
- Health rules `image_file_too_small` and `image_format_mismatch`.
- *Apply this choice to all remaining movies* in the custom-genre dialog and *Skip all remaining* in the Normalize Sources ID dialog.
- Window size and position are remembered for the main window (including maximised), every dialog and Settings, and kept on the visible screen.
- Rows refresh automatically after every change, in the background and once per batch. Metadata and artwork changes refresh without FFprobe.

### Fixed
- Images below the minimum resolution or file size were reported as corrupt. The image status now separates missing, corrupt (cannot be decoded), too small, wrong proportions and wrong format for the extension; the format is detected from the file contents.
- One minimum image quality setting is used everywhere; cached rows are re-evaluated on load.
- Sync Ratings: the zero-votes choice can be applied to all remaining movies in the run, the primary source always wins where it has a valid value, *Type Values + Apply to all* no longer skips the remaining movies, and 0.0 / 0 is never written.
- Every NFO/XML write is atomic (temporary file, then replace), and missing tags are inserted before the real closing tag (a `movie.xml` with a `<Title>` root was damaged by the v0.18.x ID writer).
- *Normalize Genres* and *Delete extrafanart* now refresh the affected rows.

### Changed
- Self-test `tests/selftest_v0_19_0.py` with about 285 checks (was 129), run in CI under a virtual display. The maximised-window check runs on Windows only, because Tk on Linux has no "zoomed" state.
- Background dialogs use one event-based helper instead of polling.

## v0.18.4 — 2026-10-11

Faster scans on large and network libraries, new tools for finding problems in big catalogues, duplicate detection, and fixes for stale or incomplete health information.

### Added
- **Parallel scanning**: folders, metadata and images are read by several workers at once (*Settings → Tools*: `scan_workers`, default 6; `ffprobe_workers`, default 2), and each movie folder is listed only once per scan. This matters most on network shares.
- **Quick Scan** now probes changed movies with FFprobe when the FFprobe box is ticked.
- **Large-catalogue tools**: click the Errors or Warnings counter to filter the table, tick *Problems only*, filter by health reason, hide columns with *Tools → Choose Columns…*, and see *Tools → Library Statistics*.
- **Duplicate detection**: new health rule `duplicate_movie` (same ID, or same title and year, in another folder) and a *Duplicate Movies Report* in the Tools menu.
- **Copy poster.jpg → folder.jpg** where the two differ: right-click, for a selection, or for the whole library from the Tools menu. A backup is made first.
- **Export**: new fields IMDB Link, TMDB Link, Outline and Plot, and a new **Identify** preset (name, year, IMDB link, TMDB link, outline) so the reader of the file can recognise each movie.
- Kodi v17+ `<ratings>` blocks are read as well as the legacy flat rating tags.
- *Tools → Recompute Health Status*.

### Fixed
- *Update (no FFprobe)* did not re-read external subtitle files, so the subtitle and *Lang OK?* columns could stay out of date.
- Health status is recomputed whenever rows are loaded from the cache or a saved results file, so stale "title mismatch" reasons from v0.18.2 no longer appear.
- The Health Status Report dropped the warnings of movies that also had errors; it now lists both.
- Title comparison tolerates Unicode, HTML-entity and quote differences (for example `&amp;` against `&`, or curly against straight quotes).
- The source did not start on Python 3.10 and 3.11 (an f-string in the Duplicate Movies Report used a backslash escape, which only Python 3.12+ accepts). The Windows exe was not affected.

### Changed
- Self-test `tests/selftest_v0_18_4.py` with 129 checks (was 98), run in CI under a virtual display.
- The repository launcher `MediaClinic.bat` now starts `mediaclinic.py` from its own folder.

## v0.18.3 — 2026-10-09

First release with a ready-to-run Windows build (`MediaClinic-0.18.3-win64.zip`). Export, faster scans, many corrected health messages, and about 1,900 lines of duplicated or dead code removed.

### Added
- **Export Movie List…** (Tools menu, the **Export…** button, `Ctrl+Shift+E`): column presets Basic, Standard and All or a custom selection; all movies or only the current filtered and sorted view; CSV (comma, default), CSV (semicolon, for Excel in Swiss, German, Portuguese and French locales), tab-separated, plain `Name (Year)` list, or an Excel `.xlsx` workbook (needs `openpyxl`). New module `export_list.py`.
- Scan results now live in `last_results.json` next to `settings.json` instead of inside it, so the settings file shrinks from megabytes to kilobytes and a scan no longer rewrites it every few rows.
- Each NFO, XML and image header is read once per movie during a scan, which makes the metadata phase noticeably faster.
- Health rules **IMDB ID present in one file only** and **TMDB ID present in one file only**.
- Compact mode now reduces the row height; `Esc` cancels a running scan.
- Help text rewritten to match the real shortcuts and menus.
- Windows build: when frozen, `logs/` and `backup/` are created next to `MediaClinic.exe`.

### Fixed
- *Tools → Run Improvements Check — All Movies* failed with "name `_run_improvements_check` is not defined".
- The Settings menu opened the wrong tab (Ratings opened Health Rules, Genres opened Ratings, …); a Health Rules entry was added.
- Quick Scan never detected modified movies, and computed health before the FFprobe data was restored.
- *Update Scan (no/with FFprobe)* after a settings save both followed the FFprobe checkbox instead of the button pressed.
- Full Scan without FFprobe dropped the Audio column.
- Source, Rating and Votes health messages were swapped: "conflict" was shown for an empty tag while real conflicts were silent.
- Title mismatch compared all four title tags; it now compares only the NFO `<title>` with the XML `<LocalTitle>`.
- The TMDB image download never retried on 429, 5xx or timeout (exception handlers were in the wrong order).
- OMDb key validation accepted invalid keys.
- Scroll-wheel bindings leaked after closing the Search Sources window and the Health Rules tab.
- Column widths are restored even without a saved session; the start-up log line reported the wrong version.

### Changed
- About 1,900 lines removed from the main script: duplicated settings, backup and quality code is now imported from `settings_model.py` and `settings_controller.py`; the Help text moved to `help_text.py` and the genre tables to `genre_data.py`; dead code and series placeholders removed.
- Self-test (`tests/selftest_v0_18_3.py`, 98 checks) now runs in CI under a virtual display with FFmpeg installed.

## v0.18.2

- Configurable Health Rules engine (*Settings → Health Rules*) with error and warning groups, levels and thresholds; in-memory health update after saving.
- Health Status Report (right-click and Tools menu); filter bar above the table (`Ctrl+F`); required audio and subtitle language rules.

## v0.18.0

- Column widths persisted between sessions; Replace All Backdrops (backup, delete, re-download); Open on Fanart.tv; resilient TMDB image downloader with retries; backdrop counting tolerates numbering gaps.

## Earlier

See `archive/versions/` for every version since the first 12 KB folder scanner.
