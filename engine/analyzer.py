"""High performance disk and directory analyzer."""
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Tuple

from .cleaner import tree_size
from .policy import Target, cache_targets, report_only_paths
from .safety import is_reparse_point

MB = 1024 ** 2
GB = 1024 ** 3


def get_drive_usage(drive: str = "C:") -> Dict[str, float]:
    """Returns total, used, free GB and percent free for a given drive."""
    total, used, free = shutil.disk_usage(drive)
    return {
        "drive": drive,
        "total_gb": round(total / GB, 2),
        "used_gb": round(used / GB, 2),
        "free_gb": round(free / GB, 2),
        "percent_free": round((free / total) * 100, 2),
    }


def _sizes(paths: List[str]) -> List[int]:
    """Sizes in bytes, computed in parallel. Missing paths and links count as 0."""
    def one(path: str) -> int:
        if not os.path.isdir(path) or is_reparse_point(path):
            return 0
        return tree_size(path)

    with ThreadPoolExecutor(max_workers=8) as pool:
        return list(pool.map(one, paths))


def scan_cache_targets(include_rebuildable: bool = False, min_mb: float = 1.0) -> List[Tuple[Target, float]]:
    """Cleanable cache directories (never user data) with their size in MB, largest first."""
    targets = [t for t in cache_targets() if include_rebuildable or t.risk == "safe"]
    targets = [t for t in targets if os.path.isdir(t.path)]
    sizes = _sizes([t.path for t in targets])
    rows = [(t, round(s / MB, 2)) for t, s in zip(targets, sizes) if s / MB >= min_mb]
    rows.sort(key=lambda r: r[1], reverse=True)
    return rows


def scan_report_only(min_mb: float = 50.0) -> List[Tuple[str, str, float]]:
    """User data / tools that we measure but never delete: (path, label, MB)."""
    items = [(p, label) for p, label in report_only_paths() if os.path.isdir(p)]
    sizes = _sizes([p for p, _ in items])
    rows = [(p, label, round(s / MB, 2)) for (p, label), s in zip(items, sizes) if s / MB >= min_mb]
    rows.sort(key=lambda r: r[2], reverse=True)
    return rows


def top_children(root: str, limit: int = 12) -> List[Tuple[str, float, bool]]:
    """Largest immediate subfolders of root: (path, GB on disk, is_virtual).

    Virtual entries (junctions / cloud placeholders / phone mounts) take no space on this drive.
    """
    try:
        dirs = [e.path for e in os.scandir(root) if e.is_dir(follow_symlinks=False)]
    except OSError:
        return []
    virtual = {d: is_reparse_point(d) for d in dirs}
    real = [d for d in dirs if not virtual[d]]
    sizes = dict(zip(real, _sizes(real)))
    rows = [(d, round(sizes.get(d, 0) / GB, 2), virtual[d]) for d in dirs]
    rows.sort(key=lambda r: r[1], reverse=True)
    return rows[:limit]
