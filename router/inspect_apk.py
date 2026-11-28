#!/usr/bin/env python3
"""
Auto-router for Android APK static inspection.
Supports standalone .apk files and split archives (.apks, .xapk, .apkm).
Detects the app framework (Flutter, React Native, Unity, Xamarin, Java/Kotlin)
and runs the matching static analysis tools into an AI-friendly output folder.
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_input_apk(input_path: Path, out_dir: Path) -> tuple[Path, list[str]]:
    suffix = input_path.suffix.lower()
    if suffix == ".apk":
        return input_path, []

    splits_dir = out_dir / "extracted_splits"
    splits_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    with zipfile.ZipFile(input_path, "r") as zf:
        for name in zf.namelist():
            if name.lower().endswith(".apk"):
                dest = splits_dir / Path(name).name
                dest.write_bytes(zf.read(name))
                extracted.append(dest)

    if not extracted:
        raise ValueError(f"No .apk entries found inside split archive: {input_path.name}")

    base_apk = next((p for p in extracted if p.name.lower() == "base.apk"), None)
    if base_apk is None:
        base_apk = max(extracted, key=lambda p: p.stat().st_size)

    return base_apk, sorted(p.name for p in extracted)


def detect_apk_profile(apk_path: Path) -> dict[str, Any]:
    with zipfile.ZipFile(apk_path, "r") as zf:
        names = zf.namelist()

    evidence: dict[str, list[str]] = {
        "flutter": [],
        "react-native": [],
        "unity": [],
        "xamarin": [],
    }
    dex_files: list[str] = []
    so_files: list[str] = []
    abis: set[str] = set()
    dll_files: list[str] = []
    has_hermes_bundle = False

    for name in names:
        lower = name.lower()
        if lower.endswith(".dex") and "/" not in name:
            dex_files.append(name)
        if lower.startswith("lib/") and lower.endswith(".so"):
            so_files.append(name)
            parts = name.split("/")
            if len(parts) >= 3:
                abis.add(parts[1])
            lib_name = parts[-1].lower()
            if lib_name in ("libflutter.so", "libapp.so"):
                evidence["flutter"].append(name)
            elif lib_name in ("libreactnativejni.so", "libhermes.so", "libjsc.so"):
                evidence["react-native"].append(name)
            elif lib_name in ("libunity.so", "libil2cpp.so"):
                evidence["unity"].append(name)
            elif lib_name in ("libmonodroid.so", "libxamarin-app.so"):
                evidence["xamarin"].append(name)
        if lower == "assets/index.android.bundle":
            evidence["react-native"].append(name)
            has_hermes_bundle = True
        if lower.startswith("assemblies/") and lower.endswith(".dll"):
            dll_files.append(name)
            evidence["xamarin"].append(name)

    framework = "java-kotlin"
    for candidate in ("flutter", "react-native", "unity", "xamarin"):
        if evidence[candidate]:
            framework = candidate
            break

    return {
        "apk_name": apk_path.name,
        "file_size_bytes": apk_path.stat().st_size,
        "sha256": sha256_file(apk_path),
        "framework": framework,
        "framework_evidence": {k: v[:10] for k, v in evidence.items() if v},
        "dex_files": sorted(dex_files),
        "abis": sorted(abis),
        "native_libs_count": len(so_files),
        "native_libs_sample": sorted(so_files)[:25],
        "has_rn_bundle": has_hermes_bundle,
        "xamarin_dlls_count": len(dll_files),
        "total_zip_entries": len(names),
    }


def run_cmd(cmd: list[str], timeout: int = 300) -> dict[str, Any]:
    if shutil.which(cmd[0]) is None:
        return {
            "command": " ".join(cmd),
            "status": "skipped",
            "reason": f"Tool '{cmd[0]}' not found in PATH",
        }
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return {
            "command": " ".join(cmd),
            "status": "ok" if proc.returncode == 0 else "error",
            "returncode": proc.returncode,
            "stdout_tail": proc.stdout[-1500:],
            "stderr_tail": proc.stderr[-1500:],
        }
    except subprocess.TimeoutExpired:
        return {
            "command": " ".join(cmd),
            "status": "timeout",
            "reason": f"Exceeded {timeout}s timeout",
        }


def run_pipeline(input_path: Path, out_dir: Path, decompile: bool = True) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    apk_path, split_apks = resolve_input_apk(input_path, out_dir)
    profile = detect_apk_profile(apk_path)
    if split_apks:
        profile["split_archive_source"] = input_path.name
        profile["split_apks"] = split_apks

    steps: dict[str, Any] = {}
    steps["apkid"] = run_cmd(["apkid", "-j", str(apk_path)], timeout=120)

    if decompile:
        apktool_dir = out_dir / "resources"
        steps["apktool_resources"] = run_cmd(
            ["apktool", "d", "-f", "--no-src", str(apk_path), "-o", str(apktool_dir)],
            timeout=180,
        )

        fw = profile["framework"]
        if fw == "java-kotlin":
            jadx_dir = out_dir / "jadx_src"
            steps["jadx"] = run_cmd(
                ["jadx", "--deobf", "-d", str(jadx_dir), str(apk_path)],
                timeout=300,
            )
        elif fw == "react-native":
            rn_dir = out_dir / "react_native"
            rn_dir.mkdir(parents=True, exist_ok=True)
            bundle_out = rn_dir / "index.android.bundle"
            with zipfile.ZipFile(apk_path, "r") as zf:
                if "assets/index.android.bundle" in zf.namelist():
                    bundle_out.write_bytes(zf.read("assets/index.android.bundle"))
                    steps["hermes_dec"] = run_cmd(
                        ["hbc-decompiler", str(bundle_out), str(rn_dir / "decompiled.js")],
                        timeout=180,
                    )
            steps["jadx"] = run_cmd(
                ["jadx", "-d", str(out_dir / "jadx_src"), str(apk_path)],
                timeout=240,
            )
        elif fw == "flutter":
            steps["jadx_wrapper"] = run_cmd(
                ["jadx", "-d", str(out_dir / "jadx_src"), str(apk_path)],
                timeout=240,
            )
            steps["flutter_note"] = {
                "status": "info",
                "message": "Flutter app detected (libflutter.so / libapp.so). "
                           "Java wrapper decompiled to jadx_src/. For Dart AOT symbols, "
                           "inspect lib/<abi>/libapp.so with Blutter or Ghidra.",
            }
        elif fw == "unity":
            steps["unity_note"] = {
                "status": "info",
                "message": "Unity IL2CPP app detected. Extract libil2cpp.so and "
                           "assets/bin/Data/Managed/Metadata/global-metadata.dat for Il2CppDumper.",
            }
        elif fw == "xamarin":
            xam_dir = out_dir / "xamarin_assemblies"
            xam_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(apk_path, "r") as zf:
                for name in zf.namelist():
                    if name.lower().startswith("assemblies/") and name.lower().endswith(".dll"):
                        target = xam_dir / Path(name).name
                        target.write_bytes(zf.read(name))
            steps["xamarin_extract"] = {
                "status": "ok",
                "message": f"Extracted DLLs to {xam_dir}. Inspect with ILSpy.",
            }

    report = {
        "profile": profile,
        "output_dir": str(out_dir),
        "steps": steps,
    }

    (out_dir / "analysis_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    write_markdown_summary(report, out_dir / "SUMMARY.md")
    return report


def write_markdown_summary(report: dict[str, Any], summary_path: Path) -> None:
    p = report["profile"]
    lines = [
        f"# Static Inspection Summary: {p['apk_name']}",
        "",
        f"- **Detected Framework:** `{p['framework']}`",
        f"- **File Size:** {p['file_size_bytes']:,} bytes",
        f"- **SHA-256:** `{p['sha256']}`",
        f"- **DEX Files:** {len(p['dex_files'])}",
        f"- **Native ABIs:** {', '.join(p['abis']) if p['abis'] else 'None'}",
        f"- **Native `.so` Libraries:** {p['native_libs_count']}",
    ]
    if p.get("split_apks"):
        lines.append(f"- **Split Archive Entries:** {', '.join(p['split_apks'])}")
    lines.extend(["", "## Pipeline Steps"])
    for name, info in report["steps"].items():
        status = info.get("status", "unknown")
        lines.append(f"- **{name}:** `{status}`")
    lines.extend([
        "",
        "## Next Steps for Clean-Room Design",
        "1. Inspect `resources/AndroidManifest.xml` for activities, permissions, and app structure.",
        "2. Review high-level architecture in `jadx_src/` or framework-specific output.",
        "3. Scaffold a fresh offline app (`scaffold_android_app`) or full-stack app (`scaffold_fullstack_app`) under `workspace/apps/<app_name>/`.",
        "4. Build an installable APK with: `docker compose run --rm builder /app/scripts/build_apk.sh <app_name>`",
    ])
    summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-detect APK type and run static analysis.")
    parser.add_argument("apk", type=Path, help="Path to the .apk, .apks, .xapk, or .apkm file")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory (default: /work/analysis/<apk_stem>)",
    )
    parser.add_argument(
        "--no-decompile",
        action="store_true",
        help="Only detect framework and fingerprint without running jadx/apktool",
    )
    args = parser.parse_args()

    if not args.apk.is_file():
        print(f"Error: File not found: {args.apk}", file=sys.stderr)
        return 1

    out_dir = args.output_dir or Path("/work/analysis") / args.apk.stem
    report = run_pipeline(args.apk, out_dir, decompile=not args.no_decompile)
    print(json.dumps(report["profile"], indent=2))
    print(f"\nFull report written to: {out_dir / 'analysis_report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
