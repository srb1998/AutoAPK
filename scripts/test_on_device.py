#!/usr/bin/env python3
"""
Automated Android device QA & crash-check loop for AutoAPK.
Installs an APK over USB or Wireless ADB, launches it, monitors logcat for fatal crashes
(Java/Kotlin AndroidRuntime, Godot errors, native SIGSEGV/SIGABRT), and captures a live
screenshot into workspace/output/<app>-preview.png.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

CRASH_PATTERNS = [
    r"FATAL EXCEPTION",
    r"AndroidRuntime.*Process: ",
    r"Fatal signal \d+",
    r"backtrace:",
    r"SCRIPT ERROR:",
]


def run_adb(args: list[str], serial: str | None = None, timeout: int = 60) -> subprocess.CompletedProcess:
    cmd = ["adb"]
    if serial:
        cmd.extend(["-s", serial])
    cmd.extend(args)
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)


def list_devices() -> list[str]:
    proc = run_adb(["devices"], timeout=15)
    devices = []
    for line in proc.stdout.splitlines()[1:]:
        parts = line.strip().split()
        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])
    return devices


def main() -> int:
    parser = argparse.ArgumentParser(description="Install APK via ADB, launch, check logcat for crashes, and capture screenshot.")
    parser.add_argument("apk", type=Path, help="Path to .apk file (e.g. workspace/output/my-app-debug.apk)")
    parser.add_argument("--package", type=str, required=True, help="Android package name (e.g. com.srb.myapp)")
    parser.add_argument("--wait", type=float, default=6.0, help="Seconds to monitor after launch (default: 6)")
    parser.add_argument("--screenshot", type=Path, default=None, help="Output PNG path (default: <apk_stem>-preview.png)")
    parser.add_argument("--serial", type=str, default=None, help="Specific ADB device serial")
    args = parser.parse_args()

    if not shutil.which("adb"):
        print(json.dumps({"passed": False, "error": "adb not found in PATH"}), file=sys.stderr)
        return 1
    if not args.apk.is_file():
        print(json.dumps({"passed": False, "error": f"APK not found: {args.apk}"}), file=sys.stderr)
        return 1

    devices = list_devices()
    if not devices:
        print(json.dumps({
            "passed": False,
            "error": "No authorized Android device connected via ADB.",
            "hint": "Enable USB Debugging (or Wireless Debugging) on your phone and connect it before running test_on_device.py.",
        }, indent=2), file=sys.stderr)
        return 2

    serial = args.serial or devices[0]

    # 1. Install APK
    inst = run_adb(["install", "-r", "-t", str(args.apk)], serial=serial, timeout=120)
    if inst.returncode != 0:
        print(json.dumps({
            "passed": False,
            "stage": "install",
            "device": serial,
            "stderr": (inst.stdout + "\n" + inst.stderr).strip()[-1200:],
        }, indent=2), file=sys.stderr)
        return 1

    # 2. Clear logcat & launch app
    run_adb(["logcat", "-c"], serial=serial, timeout=15)
    launch = run_adb(
        ["shell", "monkey", "-p", args.package, "-c", "android.intent.category.LAUNCHER", "1"],
        serial=serial,
        timeout=30,
    )
    if launch.returncode != 0:
        print(json.dumps({
            "passed": False,
            "stage": "launch",
            "device": serial,
            "stderr": (launch.stdout + "\n" + launch.stderr).strip()[-800:],
        }, indent=2), file=sys.stderr)
        return 1

    time.sleep(max(1.0, args.wait))

    # 3. Capture screenshot
    shot_path = args.screenshot or args.apk.with_name(f"{args.apk.stem}-preview.png")
    shot_path.parent.mkdir(parents=True, exist_ok=True)
    shot_cmd = ["adb"] + (["-s", serial] if serial else []) + ["exec-out", "screencap", "-p"]
    shot_proc = subprocess.run(shot_cmd, capture_output=True, timeout=20, check=False)
    screenshot_saved = False
    if shot_proc.returncode == 0 and shot_proc.stdout.startswith(b"\x89PNG"):
        shot_path.write_bytes(shot_proc.stdout)
        screenshot_saved = True

    # 4. Inspect logcat for crashes
    log_proc = run_adb(["logcat", "-d", "-v", "time"], serial=serial, timeout=20)
    crash_lines: list[str] = []
    combined_re = re.compile("|".join(CRASH_PATTERNS))
    for line in log_proc.stdout.splitlines():
        if combined_re.search(line) and (args.package in line or "FATAL EXCEPTION" in line or "Fatal signal" in line or "SCRIPT ERROR" in line):
            crash_lines.append(line)

    # Check if process is still alive
    pid_proc = run_adb(["shell", "pidof", args.package], serial=serial, timeout=10)
    still_running = bool(pid_proc.stdout.strip())

    passed = len(crash_lines) == 0 and still_running
    report = {
        "passed": passed,
        "device": serial,
        "package": args.package,
        "still_running": still_running,
        "screenshot": str(shot_path) if screenshot_saved else None,
        "crash_count": len(crash_lines),
        "crash_lines": crash_lines[:30],
    }
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
