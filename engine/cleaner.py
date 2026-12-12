"""Safe and automated cleaning execution module."""
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional

from .policy import KEEP_CHILDREN
from .safety import is_reparse_point, is_safe_to_delete


@dataclass
class CleanResult:
    freed_bytes: int = 0
    items: int = 0
    skipped: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    def merge(self, other: "CleanResult") -> None:
        self.freed_bytes += other.freed_bytes
        self.items += other.items
        self.skipped += other.skipped
        self.errors += other.errors


def tree_size(path: str) -> int:
    """Total bytes under path, never following junctions, symlinks or cloud placeholders."""
    total = 0
    stack = [path]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    try:
                        if entry.is_symlink() or is_reparse_point(entry.path):
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        else:
                            total += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        continue
        except OSError:
            continue
    return total


def _remove(path: str) -> None:
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    else:
        os.remove(path)


def clean_directory_contents(
    directory: str,
    dry_run: bool = False,
    keep: Optional[Dict[str, str]] = None,
    allow_inside: Iterable[str] = (),
) -> CleanResult:
    """Deletes what is inside `directory` but keeps the directory itself."""
    result = CleanResult()
    keep = KEEP_CHILDREN if keep is None else keep
    keep_names = {k.lower() for k in keep}

    if not os.path.isdir(directory):
        return result

    if is_reparse_point(directory) or not is_safe_to_delete(directory, allow_inside):
        result.skipped.append(f"Skipped protected path: {directory}")
        return result

    try:
        children = list(os.scandir(directory))
    except OSError as exc:
        result.errors.append(f"Cannot list {directory}: {exc}")
        return result

    for child in children:
        if child.name.lower() in keep_names:
            result.skipped.append(f"Kept {child.path} ({keep.get(child.name) or keep.get(child.name.lower())})")
            continue
        if is_reparse_point(child.path):
            result.skipped.append(f"Skipped link/placeholder: {child.path}")
            continue

        size = tree_size(child.path) if child.is_dir(follow_symlinks=False) else _file_size(child)
        if dry_run:
            result.freed_bytes += size
            result.items += 1
            continue
        try:
            _remove(child.path)
            result.freed_bytes += size
            result.items += 1
        except OSError:
            # Locked by a running app: normal for caches, not an error worth surfacing loudly.
            result.skipped.append(f"In use, left in place: {child.path}")
    return result


def _file_size(entry: os.DirEntry) -> int:
    try:
        return entry.stat(follow_symlinks=False).st_size
    except OSError:
        return 0


def clean_paths(paths: List[str], dry_run: bool = False) -> CleanResult:
    """Cleans the contents of every listed directory. Missing paths are ignored."""
    total = CleanResult()
    for path in paths:
        total.merge(clean_directory_contents(path, dry_run=dry_run))
    return total


def empty_recycle_bin(drive_letter: str = "C") -> None:
    """Empties the recycle bin of a drive. Best effort."""
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"Clear-RecycleBin -DriveLetter {drive_letter} -Force -ErrorAction SilentlyContinue"],
            timeout=30,
            capture_output=True,
        )
    except Exception:
        pass
