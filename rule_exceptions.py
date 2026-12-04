# =============================================================================
# rule_exceptions.py
# Metadata & MediaClinic — accepted exceptions to a health rule (pure)        ### NEW v0.20.3 EX1 ###
# Author:  Luiz Junqueira & Claude AI
#
# The user accepts ONE item as an exception to ONE health rule ("below 720p: no better copy exists"); the rule stays
# on for every other item. An exception is {"key": <item key>, "code": <rule code>, "name": <shown name>,
# "note": <the user's words>, "added": "YYYY-MM-DD"}. The item key is the caller's (today the movie folder's _pkey;
# F6 / F2 add the file to it). No I/O, no Tk: the file is read and written by settings_controller.
# =============================================================================
from __future__ import annotations

from typing import Iterable, Sequence

# Rules that can never be accepted: without them the item is not usable at all (or the row would lie).
NOT_ACCEPTABLE = frozenset({"missing_video_file"})


def clean(data) -> list[dict]:
    """The exceptions of a loaded file ({"version": 1, "exceptions": [...]}); raises ValueError on a wrong shape."""
    items = data.get("exceptions") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise ValueError("no 'exceptions' list")
    out, seen = [], set()
    for e in items:
        if not (isinstance(e, dict) and isinstance(e.get("key"), str) and isinstance(e.get("code"), str)
                and e["key"] and e["code"]):
            continue
        k = (e["key"], e["code"])
        if k in seen:
            continue
        seen.add(k)
        out.append({"key": e["key"], "code": e["code"], "name": str(e.get("name") or ""),
                    "note": str(e.get("note") or ""), "added": str(e.get("added") or "")})
    return out


def index(exceptions: Iterable[dict]) -> dict[str, frozenset]:
    """{item key: the accepted rule codes} for fast lookups while health is computed."""
    out: dict[str, set] = {}
    for e in exceptions:
        out.setdefault(e["key"], set()).add(e["code"])
    return {k: frozenset(v) for k, v in out.items()}


def split(reasons: Sequence, codes: frozenset, code_of) -> tuple[list, list]:
    """(kept, accepted): the reasons whose rule code is accepted for this item move to *accepted*.
    code_of(reason) gives a reason's rule code ("" for a reason without one: always kept)."""
    if not codes:
        return list(reasons), []
    kept, acc = [], []
    for r in reasons:
        (acc if (code_of(r) or "") in codes else kept).append(r)
    return kept, acc


def status_of(errors: Sequence, warnings: Sequence) -> str:
    """The health status after the accepted reasons are gone."""
    return "error" if errors else ("warning" if warnings else "ok")


def add(exceptions: list[dict], key: str, code: str, name: str = "", note: str = "", added: str = "") -> bool:
    """Add one exception (False when it is there already or the rule can never be accepted)."""
    if not key or not code or code in NOT_ACCEPTABLE:
        return False
    if any(e["key"] == key and e["code"] == code for e in exceptions):
        return False
    exceptions.append({"key": key, "code": code, "name": name, "note": note, "added": added})
    return True


def remove(exceptions: list[dict], pairs: Iterable[tuple[str, str]]) -> int:
    """Remove the (key, code) pairs; returns how many went."""
    drop = set(pairs)
    before = len(exceptions)
    exceptions[:] = [e for e in exceptions if (e["key"], e["code"]) not in drop]
    return before - len(exceptions)


def rekey(exceptions: list[dict], old_key: str, new_key: str, new_name: str = "") -> int:
    """An item that moved (Rename Movie Folders, Move to Discard Folder + Undo) keeps its exceptions."""
    n = 0
    for e in exceptions:
        if e["key"] == old_key:
            e["key"] = new_key
            if new_name:
                e["name"] = new_name
            n += 1
    return n


def payload(exceptions: Sequence[dict]) -> dict:
    """What the file holds."""
    return {"version": 1, "exceptions": [dict(e) for e in exceptions]}
