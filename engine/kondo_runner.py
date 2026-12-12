"""Bridge between WinStorageGuard and Kondo (GUI & CLI project cleaner)."""
import os
import shutil
import subprocess
import sys
from typing import Optional


def find_kondo_binary(ui: bool = False) -> Optional[str]:
    """Finds the full executable path for kondo or kondo-ui."""
    binary_name = "kondo-ui.exe" if ui else "kondo.exe"

    # 1. Check standard PATH
    path = shutil.which(binary_name)
    if path and os.path.exists(path):
        return path

    # 2. Check WinGet portable links directory
    winget_links = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links")
    target = os.path.join(winget_links, binary_name)
    if os.path.exists(target):
        return target

    # 3. Check Cargo bin directory
    cargo_bin = os.path.expandvars(r"%USERPROFILE%\.cargo\bin")
    target_cargo = os.path.join(cargo_bin, binary_name)
    if os.path.exists(target_cargo):
        return target_cargo

    return None


def get_default_projects_dir() -> str:
    """Detects default development directory (e.g. D:\\DEV or current workspace)."""
    candidates = [
        r"D:\DEV",
        r"D:\DEV\ACTIVE",
        os.path.expandvars(r"%USERPROFILE%\source\repos"),
        os.path.expandvars(r"%USERPROFILE%\DEV"),
        os.getcwd(),
    ]
    for c in candidates:
        if os.path.isdir(c):
            return c
    return os.getcwd()


def launch_kondo_ui(target_dir: Optional[str] = None) -> int:
    """Launches the Kondo GUI application."""
    exe = find_kondo_binary(ui=True)
    if not exe:
        print("\n[!] Kondo-UI is not installed.")
        print("    Install it via: winget install --id tbillington.kondo.ui")
        return 1

    path = target_dir or get_default_projects_dir()
    print(f"\n[+] Launching Kondo GUI (working directory: {path}) ...")
    try:
        # Kondo-UI v0.8 does not accept CLI arguments; set working directory instead
        subprocess.Popen([exe], cwd=path)
        print("    Kondo GUI window opened successfully.")
        return 0
    except Exception as exc:
        print(f"    Failed to launch Kondo-UI: {exc}")
        return 1


def launch_kondo_cli(target_dir: Optional[str] = None, single_key: bool = True) -> int:
    """Runs interactive Kondo CLI in the current console."""
    exe = find_kondo_binary(ui=False)
    if not exe:
        print("\n[!] Kondo CLI is not installed.")
        print("    Install it via: winget install --id tbillington.kondo")
        return 1

    path = target_dir or get_default_projects_dir()
    print(f"\n[+] Starting Kondo CLI for: {path}")
    print("    Scans: node_modules, target, build, .venv, .dart_tool, etc.")
    print("    Press 'y' to clean or 'n' to skip each project.\n")

    cmd = [exe]
    if single_key:
        cmd.append("--single-key")
    cmd.append(path)

    try:
        res = subprocess.run(cmd, check=False)
        return res.returncode
    except Exception as exc:
        print(f"    Error running Kondo: {exc}")
        return 1

