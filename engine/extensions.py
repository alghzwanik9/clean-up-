"""Finds and prunes stale versions of editor extensions left behind by auto-updates."""
import json
import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .cleaner import CleanResult, _remove, tree_size
from .safety import is_reparse_point, is_safe_to_delete

# Editors cleaned by default. Antigravity is opt-in: the user keeps those untouched.
DEFAULT_EDITORS = {"vscode": ".vscode", "cursor": ".cursor"}
OPT_IN_EDITORS = {"antigravity": ".antigravity", "antigravity-ide": ".antigravity-ide"}

_NAME = re.compile(r"^(?P<id>.+?)-(?P<ver>\d+(?:\.\d+)+)(?:-(?P<plat>[A-Za-z0-9_]+-[A-Za-z0-9_]+))?$")


@dataclass(frozen=True)
class StaleExtension:
    path: str
    extension_id: str
    version: str
    newest: str
    size_bytes: int


def _parse(dirname: str) -> Optional[Tuple[str, Tuple[int, ...], str, str]]:
    match = _NAME.match(dirname)
    if not match:
        return None
    version = match.group("ver")
    key = (match.group("id").lower(), match.group("plat") or "")
    return key[0], tuple(int(p) for p in version.split(".")), key[1], version


def _registered(root: str) -> set:
    """Directory names the editor still lists as installed (extensions.json)."""
    path = os.path.join(root, "extensions.json")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return set()
    names = set()
    for entry in data if isinstance(data, list) else []:
        rel = (entry.get("relativeLocation") or "") if isinstance(entry, dict) else ""
        if rel:
            names.add(rel.lower())
    return names


def find_stale(root: str) -> List[StaleExtension]:
    """Older versions of an extension in `root`; the newest of each (id, platform) is kept."""
    if not os.path.isdir(root):
        return []

    registered = _registered(root)
    groups: Dict[Tuple[str, str], List[Tuple[Tuple[int, ...], str, str]]] = {}
    for entry in os.scandir(root):
        if not entry.is_dir(follow_symlinks=False) or is_reparse_point(entry.path):
            continue
        parsed = _parse(entry.name)
        if parsed is None:
            continue
        ext_id, ver_tuple, plat, ver_text = parsed
        groups.setdefault((ext_id, plat), []).append((ver_tuple, ver_text, entry.name))

    stale: List[StaleExtension] = []
    for members in groups.values():
        if len(members) < 2:
            continue
        members.sort(reverse=True)
        newest_text = members[0][1]
        for _, ver_text, name in members[1:]:
            if name.lower() in registered:
                continue  # editor still points at this exact folder: leave it
            full = os.path.join(root, name)
            stale.append(StaleExtension(full, _parse(name)[0], ver_text, newest_text, tree_size(full)))
    stale.sort(key=lambda s: s.size_bytes, reverse=True)
    return stale


def editor_roots(include_antigravity: bool = False) -> Dict[str, str]:
    home = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    editors = dict(DEFAULT_EDITORS)
    if include_antigravity:
        editors.update(OPT_IN_EDITORS)
    return {name: os.path.join(home, folder, "extensions") for name, folder in editors.items()}


def prune_stale(root: str, dry_run: bool = True) -> CleanResult:
    """Deletes stale extension versions found in `root`."""
    result = CleanResult()
    for item in find_stale(root):
        if not is_safe_to_delete(item.path, allow_inside=[root]):
            result.skipped.append(f"Skipped protected path: {item.path}")
            continue
        if not dry_run:
            try:
                _remove(item.path)
            except OSError:
                result.skipped.append(f"In use, left in place: {item.path}")
                continue
        result.freed_bytes += item.size_bytes
        result.items += 1
    return result
