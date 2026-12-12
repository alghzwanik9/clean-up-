"""Safety enforcement layer to prevent accidental data loss."""
import os
from typing import Iterable

from .policy import PROTECTED_ROOTS, protected_trees

REPARSE_POINT = 0x400  # junctions, symlinks, cloud-file placeholders (OneDrive, phone mounts)


def _norm(path: str) -> str:
    return os.path.normcase(os.path.abspath(path)).rstrip("\\") or "\\"


def is_reparse_point(path: str) -> bool:
    """True for junctions, symlinks and cloud placeholders. Cleaners must never follow these.

    Uses GetFileAttributesW directly: os.stat() follows cloud-file reparse tags (OneDrive, phone
    mounts) and hides the flag, which made virtual folders look like real disk usage.
    """
    try:
        import ctypes

        attrs = ctypes.windll.kernel32.GetFileAttributesW(os.path.abspath(path))
    except (AttributeError, OSError):
        try:
            attrs = os.stat(path, follow_symlinks=False).st_file_attributes
        except (OSError, AttributeError):
            return False
    if attrs == 0xFFFFFFFF or attrs < 0:  # INVALID_FILE_ATTRIBUTES
        return False
    return bool(attrs & REPARSE_POINT)


def _is_inside(path: str, tree: str) -> bool:
    return path == tree or path.startswith(tree + "\\")


def is_safe_to_delete(target_path: str, allow_inside: Iterable[str] = ()) -> bool:
    """A path is safe only if it is not a protected root and not inside a protected tree.

    `allow_inside` lifts protection of enclosing trees for children of the given directories
    (used for pruning stale extension versions inside an otherwise protected extensions dir).
    The allowed directory itself stays protected.
    """
    if not target_path or len(target_path.strip()) < 4:
        return False

    norm_target = _norm(target_path)

    if len(norm_target) <= 3:  # a drive root such as "c:" or "c:\"
        return False

    for root in PROTECTED_ROOTS:
        if norm_target == _norm(root):
            return False

    allowed = [_norm(a) for a in allow_inside]
    for tree in protected_trees():
        norm_tree = _norm(tree)
        if not _is_inside(norm_target, norm_tree):
            continue
        lifted = any(
            norm_target != a and _is_inside(norm_target, a) and _is_inside(a, norm_tree)
            for a in allowed
        )
        if not lifted:
            return False

    home = os.environ.get("USERPROFILE")
    if home and norm_target == _norm(home):
        return False

    return True
