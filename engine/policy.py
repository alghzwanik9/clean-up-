"""Single source of truth: what may be cleaned and what must never be touched."""
import os
from dataclasses import dataclass
from typing import Dict, List, Tuple

SAFE = "safe"            # regenerated silently by the owning app
REBUILD = "rebuild"      # regenerated, but slow (re-download / re-index)


@dataclass(frozen=True)
class Target:
    path: str
    label: str
    risk: str = SAFE


def _local() -> str:
    return os.environ.get("LOCALAPPDATA") or os.path.expanduser(r"~\AppData\Local")


def _roaming() -> str:
    return os.environ.get("APPDATA") or os.path.expanduser(r"~\AppData\Roaming")


def _home() -> str:
    return os.environ.get("USERPROFILE") or os.path.expanduser("~")


def _temp() -> str:
    return os.environ.get("TEMP") or os.path.join(_local(), "Temp")


def cache_targets() -> List[Target]:
    """Directories whose *contents* may be deleted. The directory itself is kept."""
    local, roaming, home = _local(), _roaming(), _home()
    browsers = {
        "Chrome": os.path.join(local, "Google", "Chrome", "User Data", "Default"),
        "Edge": os.path.join(local, "Microsoft", "Edge", "User Data", "Default"),
    }
    targets = [
        Target(_temp(), "User Temp"),
        Target(r"C:\Windows\Temp", "Windows Temp"),
        Target(os.path.join(local, "npm-cache"), "npm cache"),
        Target(os.path.join(local, "pip", "cache"), "pip cache"),
        Target(os.path.join(local, "pypoetry", "cache"), "Poetry cache"),
        Target(os.path.join(local, ".dartServer"), "Dart analysis server cache"),
        Target(os.path.join(local, "D3DSCache"), "DirectX shader cache"),
        Target(os.path.join(roaming, "Code", "CachedExtensionVSIXs"), "VS Code downloaded VSIX"),
        Target(os.path.join(roaming, "Code", "CachedData"), "VS Code compiled-code cache"),
        Target(os.path.join(roaming, "Code", "Crashpad"), "VS Code crash reports"),
        Target(os.path.join(roaming, "Cursor", "CachedExtensionVSIXs"), "Cursor downloaded VSIX"),
        Target(r"C:\Windows\SoftwareDistribution\Download", "Windows Update downloads"),
    ]
    for name, base in browsers.items():
        for sub in ("Cache", "Code Cache", "GPUCache"):
            targets.append(Target(os.path.join(base, sub), f"{name} {sub}"))
        targets.append(Target(os.path.join(base, "Service Worker"), f"{name} Service Worker", REBUILD))
    targets += [
        Target(os.path.join(home, ".gradle", "caches"), "Gradle caches", REBUILD),
        Target(os.path.join(local, "Pub", "Cache"), "Dart/Flutter pub cache", REBUILD),
        Target(os.path.join(local, "ms-playwright"), "Playwright browsers", REBUILD),
    ]
    return targets


# Children of a cleaned directory that must survive (name -> reason).
# Claude Code keeps its live session scratch files in %TEMP%\claude.
KEEP_CHILDREN: Dict[str, str] = {
    "claude": "Claude Code session scratch space",
}


def report_only_paths() -> List[Tuple[str, str]]:
    """User data and installed tools. Reported in analysis, NEVER deleted."""
    local, roaming, home = _local(), _roaming(), _home()
    return [
        (os.path.join(home, ".claude"), "Claude Code settings, memory, history"),
        (os.path.join(home, ".gemini"), "Gemini / Antigravity agent data"),
        (os.path.join(home, ".antigravity"), "Antigravity extensions"),
        (os.path.join(home, ".antigravity-ide"), "Antigravity IDE extensions"),
        (os.path.join(home, ".vscode"), "VS Code extensions"),
        (os.path.join(home, ".ollama"), "Ollama state"),
        (os.path.join(home, ".sonarlint"), "SonarLint data"),
        (os.path.join(home, ".kluster"), "Kluster data"),
        (os.path.join(home, ".opencode"), "opencode data"),
        (os.path.join(home, "CrossDevice"), "Phone mount (cloud placeholders)"),
        (os.path.join(home, "OneDrive"), "OneDrive"),
        (os.path.join(roaming, "Antigravity"), "Antigravity app data"),
        (os.path.join(roaming, "Antigravity IDE"), "Antigravity IDE app data"),
        (os.path.join(roaming, "discord"), "Discord"),
        (os.path.join(roaming, "Notion"), "Notion"),
        (os.path.join(roaming, "kingsoft"), "WPS / Kingsoft"),
        (os.path.join(local, "CapCut"), "CapCut projects and data"),
        (os.path.join(local, "Arduino15"), "Arduino toolchains"),
        (os.path.join(local, "RobloxPCGDK"), "Roblox"),
        (os.path.join(local, "FortniteGame"), "Fortnite"),
        (os.environ.get("OLLAMA_MODELS", r"D:\OllamaModels"), "Ollama models"),
    ]


# Roots / trees that are never deleted nor entered by a cleaner.
PROTECTED_ROOTS = [
    r"C:\Windows\System32",
    r"C:\Program Files",
    r"C:\Program Files (x86)",
    r"C:\Users\Default",
    "C:\\",
    "D:\\",
]
PROTECTED_TREES = [r"D:\DEV"]


def protected_trees() -> List[str]:
    return PROTECTED_TREES + [p for p, _ in report_only_paths()]
