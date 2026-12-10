"""v0.20.4 LX4 (r/kodi report): on Linux / macOS the Settings Browse buttons must not filter for .exe."""
from settings_dialog import browse_filetypes

EXE = [("Executables", "*.exe"), ("All", "*.*")]


def test_windows_unchanged():
    assert browse_filetypes(EXE, is_windows=True) == EXE


def test_other_systems_show_programs_without_extension():
    assert browse_filetypes(EXE, is_windows=False) == [("All", "*")]


def test_other_filters_kept():
    assert browse_filetypes([("JSON files", "*.json"), ("All", "*.*")], is_windows=False) == \
        [("JSON files", "*.json"), ("All", "*")]
