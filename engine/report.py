"""Explains where disk space goes and why it keeps coming back."""
import os
import subprocess
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

import psutil

GB = 1024 ** 3
MB = 1024 ** 2


def pagefile_info(drive: str = "C") -> Dict[str, object]:
    """Pagefile size on disk and whether Windows manages (and grows) it automatically."""
    path = f"{drive}:\\pagefile.sys"
    size = 0
    try:
        size = os.stat(path).st_size
    except OSError:
        pass

    auto: Optional[bool] = None
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_ComputerSystem).AutomaticManagedPagefile"],
            capture_output=True, text=True, timeout=20,
        )
        out = proc.stdout.strip().lower()
        if out in ("true", "false"):
            auto = out == "true"
    except Exception:
        pass
    return {"path": path, "size_gb": round(size / GB, 2), "auto_managed": auto}


def memory_pressure() -> Dict[str, float]:
    """RAM and commit (RAM + pagefile) usage. High commit makes Windows grow the pagefile."""
    vm = psutil.virtual_memory()
    sm = psutil.swap_memory()  # on Windows this is the pagefile
    commit_limit = vm.total + sm.total
    committed = vm.used + sm.used
    return {
        "ram_total_gb": round(vm.total / GB, 1),
        "ram_free_gb": round(vm.available / GB, 1),
        "pagefile_used_gb": round(sm.used / GB, 1),
        "commit_pct": round(committed / commit_limit * 100, 0) if commit_limit else 0,
    }


def top_memory_apps(limit: int = 8) -> List[Tuple[str, int, int]]:
    """Programs grouped by name: (name, process count, MB of RAM)."""
    usage: Dict[str, List[int]] = defaultdict(list)
    for proc in psutil.process_iter(["name", "memory_info"]):
        info = proc.info
        if info.get("memory_info") is None:
            continue
        usage[(info.get("name") or "?").lower()].append(info["memory_info"].rss)
    rows = [(name, len(vals), round(sum(vals) / MB)) for name, vals in usage.items()]
    rows.sort(key=lambda r: r[2], reverse=True)
    return rows[:limit]


def advice(free_gb: float, pagefile_gb: float, auto_managed: Optional[bool], commit_pct: float) -> List[str]:
    """Plain-language hints derived from the numbers above."""
    tips: List[str] = []
    if commit_pct >= 85:
        tips.append(
            f"Memory is {commit_pct:.0f}% committed: Windows enlarges the pagefile on C: to cope. "
            "Close idle editor windows/browser tabs, then restart to shrink it."
        )
    if pagefile_gb >= 8 and auto_managed:
        tips.append(
            f"The pagefile is {pagefile_gb} GB and auto-managed. It only shrinks after a restart; "
            "set a cap in System Properties > Advanced > Performance > Virtual memory."
        )
    if free_gb < 10:
        tips.append("Under 10 GB free: run `--clean`, then `--extensions --apply`.")
    return tips
