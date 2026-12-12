"""WinStorageGuard CLI Application with Performance Optimizer."""
import argparse
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from engine.analyzer import (
    get_drive_usage,
    scan_cache_targets,
    scan_report_only,
    top_children,
)
from engine.cleaner import clean_paths, empty_recycle_bin
from engine.extensions import editor_roots, find_stale, prune_stale
from engine.optimizer import (
    check_system_integrity,
    flush_memory_working_sets,
    flush_network_caches,
    get_startup_programs,
    optimize_storage_drive,
)
from engine.scheduler import (
    get_scheduled_task_status,
    install_scheduled_task,
    uninstall_scheduled_task,
)
from engine.report import advice, memory_pressure, pagefile_info, top_memory_apps
from engine.windows_update import reset_windows_update_cache
from engine.kondo_runner import launch_kondo_ui, launch_kondo_cli


def build_parser() -> argparse.ArgumentParser:
    """Builds and returns command line arguments parser."""
    parser = argparse.ArgumentParser(
        description=(
            "WinStorageGuard - Storage & System Performance Optimizer."
        )
    )
    parser.add_argument(
        "--analyze",
        action="store_true",
        help="Run comprehensive disk and bloat analysis.",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Delete safe caches only (never user data). Asks for confirmation unless --yes.",
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Explain where space goes: biggest folders, pagefile, memory pressure.",
    )
    parser.add_argument(
        "--extensions",
        action="store_true",
        help="List stale editor-extension versions left by updates (add --apply to delete).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="With --extensions: actually delete the stale versions.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="With --clean: show what would be deleted without deleting.",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Do not ask for confirmation (used by the scheduled task).",
    )
    parser.add_argument(
        "--include-rebuildable",
        action="store_true",
        help="Also clean caches that are slow to rebuild (Gradle, pub, Playwright, service workers).",
    )
    parser.add_argument(
        "--include-antigravity",
        action="store_true",
        help="With --extensions: also prune Antigravity / Antigravity IDE extension folders.",
    )
    parser.add_argument(
        "--reset-wu",
        action="store_true",
        help="Reset stuck Windows Update downloads and services.",
    )
    parser.add_argument(
        "--install-schedule",
        action="store_true",
        help="Install automated background cleaning schedule.",
    )
    parser.add_argument(
        "--remove-schedule",
        action="store_true",
        help="Remove automated background cleaning schedule.",
    )
    parser.add_argument(
        "--schedule-status",
        action="store_true",
        help="Check status of automated schedule.",
    )
    parser.add_argument(
        "--optimize",
        action="store_true",
        help="Run system optimization pipeline (TRIM, DNS, RAM).",
    )
    parser.add_argument(
        "--trim",
        action="store_true",
        help="Execute SSD TRIM and Volume optimization on drive C:.",
    )
    parser.add_argument(
        "--flush-dns",
        action="store_true",
        help="Flush DNS resolver and network routing caches.",
    )
    parser.add_argument(
        "--startup",
        action="store_true",
        help="Scan and analyze boot-time startup applications.",
    )
    parser.add_argument(
        "--health",
        action="store_true",
        help="Verify Windows system file integrity via SFC.",
    )
    parser.add_argument(
        "--kondo-ui",
        action="store_true",
        help="Launch the Kondo GUI to clean project artifacts visually.",
    )
    parser.add_argument(
        "--kondo",
        action="store_true",
        help="Run Kondo interactive terminal cleaner for project artifacts.",
    )
    parser.add_argument(
        "--target-dir",
        type=str,
        default="",
        help="Target directory for Kondo (default: D:\\DEV or active workspace).",
    )
    return parser


def handle_startup_scan() -> None:
    """Displays boot-time startup applications."""
    print("\n[+] Scanning Startup Applications...")
    items = get_startup_programs()
    if not items:
        print("    No startup items found in monitored registries/folders.")
        return

    print(f"    Found {len(items)} startup programs registered:")
    for item in items:
        cmd_display = item["command"]
        if len(cmd_display) > 60:
            cmd_display = cmd_display[:57] + "..."
        loc = item["location"][:22]
        name = item["name"][:25]
        print(f"    [{loc:<22}] {name:<25} : {cmd_display}")


def _fmt(nbytes: float) -> str:
    gb = nbytes / 1024 ** 3
    return f"{gb:.2f} GB" if gb >= 1 else f"{nbytes / 1024 ** 2:.0f} MB"


def handle_analyze(args) -> None:
    """Read-only: cache candidates we may clean, plus user data we only report."""
    print("\n[+] Cleanable caches (safe to delete):")
    rows = scan_cache_targets(include_rebuildable=args.include_rebuildable)
    if not rows:
        print("    Nothing above 1 MB.")
    for target, size_mb in rows[:20]:
        tag = "" if target.risk == "safe" else "  [slow to rebuild]"
        print(f"    - {target.label:<32} {size_mb:>9.1f} MB{tag}")
    print(f"    Total: {sum(s for _, s in rows) / 1024:.2f} GB")

    print("\n[+] User data and tools (reported only, never deleted):")
    for path, label, size_mb in scan_report_only()[:12]:
        print(f"    - {label:<34} {size_mb / 1024:>7.2f} GB  {path}")


def handle_clean(args, before) -> None:
    """Deletes safe caches only; confirms first and supports a dry run."""
    rows = scan_cache_targets(include_rebuildable=args.include_rebuildable)
    if not rows:
        print("\n[+] No caches above 1 MB. Nothing to clean.")
        return

    print("\n[+] Will clean the contents of:")
    for target, size_mb in rows:
        print(f"    - {target.label:<32} {size_mb:>9.1f} MB")
    print(f"    Total: {sum(s for _, s in rows) / 1024:.2f} GB")

    if args.dry_run:
        print("\n[dry run] Nothing deleted.")
        return
    if not args.yes and input("\nProceed? [y/N] ").strip().lower() not in ("y", "yes"):
        print("Cancelled.")
        return

    result = clean_paths([t.path for t, _ in rows])
    empty_recycle_bin("C")
    print(f"\n    Removed {result.items} items ({_fmt(result.freed_bytes)}).")
    if result.skipped:
        print(f"    {len(result.skipped)} items left in place (in use or protected).")

    after = get_drive_usage("C:")
    print(
        f"\n[+] Cleanup Complete! Free space on C: {after['free_gb']} GB "
        f"(was {before['free_gb']} GB)"
    )


def handle_extensions(args) -> None:
    """Lists (or with --apply deletes) old extension versions left by auto-updates."""
    total = 0
    roots = editor_roots(include_antigravity=args.include_antigravity)
    for editor, root in roots.items():
        stale = find_stale(root)
        if not stale:
            continue
        size = sum(s.size_bytes for s in stale)
        total += size
        print(f"\n[+] {editor}: {len(stale)} stale versions ({_fmt(size)})")
        for s in stale[:10]:
            print(f"    - {s.extension_id} {s.version} (newest {s.newest})  {_fmt(s.size_bytes)}")
    if total == 0:
        print("\n[+] No stale extension versions found.")
        return
    if not args.apply:
        print(f"\nTotal reclaimable: {_fmt(total)}. Re-run with --apply to delete. "
              "Antigravity is skipped unless you add --include-antigravity.")
        return

    freed = 0
    for root in roots.values():
        freed += prune_stale(root, dry_run=False).freed_bytes
    print(f"\n[+] Removed stale versions: {_fmt(freed)}. Restart the editors to refresh.")


def handle_report(c_usage) -> None:
    """Where the space went, and why it keeps coming back."""
    print("\n[+] Biggest folders on C: (cloud/phone mounts are marked, they use no space)")
    for root in ("C:\\", os.environ.get("USERPROFILE", "C:\\Users")):
        print(f"\n  {root}")
        for path, gb, virtual in top_children(root, 8):
            note = "  <- virtual, not on this disk" if virtual else ""
            print(f"    {gb:>7.2f} GB  {path}{note}")

    page = pagefile_info("C")
    mem = memory_pressure()
    print("\n[+] Memory and pagefile")
    print(f"    RAM {mem['ram_total_gb']} GB, free {mem['ram_free_gb']} GB, commit {mem['commit_pct']:.0f}%")
    print(f"    Pagefile on C: {page['size_gb']} GB (auto-managed: {page['auto_managed']})")
    print("    Top memory users:")
    for name, count, mb in top_memory_apps(6):
        print(f"      {mb:>6} MB  x{count:<3} {name}")

    for tip in advice(c_usage["free_gb"], page["size_gb"], page["auto_managed"], mem["commit_pct"]):
        print(f"\n  ! {tip}")


def main():
    """Main CLI entrypoint for WinStorageGuard."""
    parser = build_parser()
    args = parser.parse_args()

    print("=" * 65)
    print("  WinStorageGuard - Storage & System Performance Optimizer")
    print("=" * 65)

    c_usage = get_drive_usage("C:")
    free_gb = c_usage["free_gb"]
    total_gb = c_usage["total_gb"]
    pct = c_usage["percent_free"]
    print(f"Drive C: Free Space: {free_gb} GB / {total_gb} GB ({pct}% Free)")

    if args.install_schedule:
        print("\n[+] Registering automated background task...")
        _, msg = install_scheduled_task()
        print(f"    {msg}")
        return

    if args.remove_schedule:
        print("\n[+] Removing automated background task...")
        _, msg = uninstall_scheduled_task()
        print(f"    {msg}")
        return

    if args.schedule_status:
        status = get_scheduled_task_status()
        state = "ACTIVE" if status["installed"] else "NOT CONFIGURED"
        print(f"\n[+] Automation Status: {state}")
        print(f"    {status['details']}")
        return

    if args.reset_wu:
        print("\n[+] Resetting Windows Update staging cache...")
        _, msg = reset_windows_update_cache()
        print(f"    {msg}")
        return

    if args.trim:
        print("\n[+] Running SSD TRIM and Volume Optimization...")
        _, msg = optimize_storage_drive("C")
        print(f"    {msg}")
        return

    if args.flush_dns:
        print("\n[+] Flushing DNS and Network Caches...")
        _, logs = flush_network_caches()
        for log in logs:
            print(f"    - {log}")
        return

    if args.startup:
        handle_startup_scan()
        return

    if args.health:
        print("\n[+] Running Windows System File Integrity Check (SFC)...")
        print("    (This may take a minute)...")
        _, msg = check_system_integrity(repair=False)
        print(f"    Result: {msg}")
        return

    if args.kondo_ui:
        sys.exit(launch_kondo_ui(args.target_dir or None))

    if args.kondo:
        sys.exit(launch_kondo_cli(args.target_dir or None))

    if args.optimize:
        print("\n[!] Running Full System Optimization Pipeline...")
        print("\n1. SSD TRIM & Drive Optimization:")
        _, msg_trim = optimize_storage_drive("C")
        print(f"   {msg_trim}")

        print("\n2. Network & DNS Cache Flush:")
        _, net_logs = flush_network_caches()
        for log in net_logs:
            print(f"   - {log}")

        print("\n3. RAM Working Sets Trim:")
        _, msg_mem = flush_memory_working_sets()
        print(f"   - {msg_mem}")

        print("\n[+] System Optimization Completed.")
        return

    if args.report:
        handle_report(c_usage)
        return

    if args.extensions:
        handle_extensions(args)
        return

    if args.clean:
        handle_clean(args, c_usage)
        return

    # Default / --analyze: read-only overview.
    handle_analyze(args)


if __name__ == "__main__":
    main()
