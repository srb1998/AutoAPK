#!/usr/bin/env python3
"""
Zero-dependency Android Adaptive Icon validator for AutoAPK.
Checks that a scaffolded app has valid 108dp VectorDrawable adaptive icon files
(background, foreground, monochrome) and proper mipmap wiring.
"""

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


def resolve_android_dir(app_dir: Path) -> Path:
    if (app_dir / "android" / "app" / "src" / "main" / "res").is_dir():
        return app_dir / "android"
    return app_dir


def check_vector(path: Path) -> list[str]:
    issues: list[str] = []
    if not path.is_file():
        return [f"Missing file: {path.name}"]
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        return [f"Invalid XML in {path.name}: {exc}"]
    if root.tag != "vector":
        issues.append(f"{path.name}: root tag should be <vector>, got <{root.tag}>")
        return issues
    vw = root.attrib.get(f"{ANDROID_NS}viewportWidth")
    vh = root.attrib.get(f"{ANDROID_NS}viewportHeight")
    if vw not in ("108", "108.0") or vh not in ("108", "108.0"):
        issues.append(f"{path.name}: viewport should be 108x108 (got {vw}x{vh})")
    paths = root.findall(".//path")
    if not paths:
        issues.append(f"{path.name}: no <path> elements found")
    return issues


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: audit_icon.py <path_to_app_dir>", file=sys.stderr)
        return 1

    android_dir = resolve_android_dir(Path(sys.argv[1]))
    res_dir = android_dir / "app" / "src" / "main" / "res"
    issues: list[str] = []

    for rel in (
        "mipmap-anydpi-v26/ic_launcher.xml",
        "mipmap-anydpi-v26/ic_launcher_round.xml",
    ):
        p = res_dir / rel
        if not p.is_file():
            issues.append(f"Missing {rel}")
        else:
            try:
                root = ET.parse(p).getroot()
                if root.tag != "adaptive-icon":
                    issues.append(f"{rel}: root tag must be <adaptive-icon>")
                if root.find("monochrome") is None:
                    issues.append(f"{rel}: missing <monochrome> layer for Android 13+ themed icons")
            except ET.ParseError as exc:
                issues.append(f"Invalid XML in {rel}: {exc}")

    for rel in (
        "drawable/ic_launcher_background.xml",
        "drawable/ic_launcher_foreground.xml",
        "drawable/ic_launcher_monochrome.xml",
    ):
        issues.extend(check_vector(res_dir / rel))

    report = {
        "android_dir": str(android_dir),
        "passed": len(issues) == 0,
        "issues": issues,
    }
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
