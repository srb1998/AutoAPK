#!/usr/bin/env python3
"""
Deterministic environment health-check and Docker profile discovery for AutoAPK.
Designed for AI coding agents (DeepSeek Harness, Claude Code, OpenCode, etc.)
to inspect Docker readiness, available profiles (core, games, music), and workspace state in one call.
"""

import json
import platform
import shutil
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = REPO_ROOT / "workspace"
SUPPORTED_EXTS = {".apk", ".apks", ".xapk", ".apkm"}

PROFILE_SPECS = {
    "core": {
        "required": True,
        "description": "APK inspection, Kotlin/Compose apps, FastAPI+Postgres full-stack, offline Web-Game Wrapper, FluidSynth MIDI audio, CC0 SFX/3D fetchers, sprite-stacking",
        "images": [
            "ghcr.io/srb1998/autoapk-toolkit:latest",
            "ghcr.io/srb1998/autoapk-builder:latest",
        ],
        "pull_cmd": "docker compose pull",
    },
    "games": {
        "required": False,
        "description": "Headless Godot 4 native 2D/3D Android exporter + Headless Blender 3D mesh optimizer + gltfpack",
        "images": [
            "ghcr.io/srb1998/autoapk-godot:latest",
            "ghcr.io/srb1998/autoapk-blender:latest",
        ],
        "pull_cmd": "docker compose --profile games pull",
    },
    "music": {
        "required": False,
        "description": "Studio AI Music Generator (ACE-Step 1.5, MIT-licensed) for original game soundtracks",
        "images": [
            "ghcr.io/srb1998/autoapk-music:latest",
        ],
        "pull_cmd": "docker compose --profile music pull",
    },
}


def run_check(cmd: list[str], timeout: int = 15) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        out = (proc.stdout or proc.stderr).strip()
        return proc.returncode == 0, out
    except FileNotFoundError:
        return False, "not found"
    except subprocess.TimeoutExpired:
        return False, "timeout"


def main() -> int:
    for sub in ("input", "analysis", "apps", "output", "keys"):
        (WORKSPACE / sub).mkdir(parents=True, exist_ok=True)

    docker_installed = shutil.which("docker") is not None
    docker_running = False
    compose_ok = False
    compose_version = ""

    profiles_report: dict[str, dict] = {}
    for name, spec in PROFILE_SPECS.items():
        profiles_report[name] = {
            "required": spec["required"],
            "description": spec["description"],
            "pull_cmd": spec["pull_cmd"],
            "images_present": {img: False for img in spec["images"]},
            "installed": False,
        }

    if docker_installed:
        docker_running, _ = run_check(["docker", "info", "--format", "{{.ServerVersion}}"])
        compose_ok, compose_version = run_check(["docker", "compose", "version", "--short"])
        if docker_running:
            for name, entry in profiles_report.items():
                for img in entry["images_present"]:
                    ok, _ = run_check(["docker", "image", "inspect", img])
                    entry["images_present"][img] = ok
                entry["installed"] = all(entry["images_present"].values())

    core_ready = profiles_report["core"]["installed"]

    input_apks = sorted(
        p.name
        for p in (WORKSPACE / "input").iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS
    )
    existing_apps = sorted(
        p.name
        for p in (WORKSPACE / "apps").iterdir()
        if p.is_dir() and not p.name.startswith(".")
    )
    output_apks = sorted(
        p.name
        for p in (WORKSPACE / "output").iterdir()
        if p.is_file() and p.suffix.lower() == ".apk"
    )
    output_bundles = sorted(
        p.name
        for p in (WORKSPACE / "output").iterdir()
        if p.is_file() and p.suffix.lower() == ".aab"
    )

    compose_path = REPO_ROOT / "docker-compose.yml"

    if not docker_installed:
        status = "docker_missing"
        next_action = (
            "Ask the user to install Docker Desktop (https://www.docker.com/products/docker-desktop/) "
            "and reply 'done' once it is open."
        )
    elif not docker_running:
        status = "docker_not_running"
        next_action = (
            "Ask the user to open Docker Desktop and wait until the engine is running, then reply 'done'."
        )
    elif not core_ready:
        status = "needs_images"
        next_action = (
            f'Run: docker compose -f "{compose_path}" pull '
            f'(if pull fails because images are not yet published or offline, run: '
            f'docker compose -f "{compose_path}" build)'
        )
    else:
        status = "ready"
        if input_apks:
            next_action = (
                f"AutoAPK is ready! Found APK(s) in workspace/input/: {', '.join(input_apks)}. "
                "Ask the user if they want to inspect one of them, share another file/URL, or build a new app."
            )
        else:
            next_action = (
                "AutoAPK is ready! Present the 4-option interactive menu: "
                "(1) Inspect an App (upload .apk/.apks/.xapk/.apkm, share a file path, or paste a URL), "
                "(2) Build an Offline Android App, "
                "(3) Build a Full-Stack App (Android + FastAPI + PostgreSQL 18), or "
                "(4) Build an Android Game (Native Godot 4 2D/3D or Fast Offline Web-Game Wrapper)."
            )

    result = {
        "status": status,
        "os": platform.system(),
        "arch": platform.machine(),
        "repo_root": str(REPO_ROOT),
        "compose_file": str(compose_path),
        "docker_installed": docker_installed,
        "docker_running": docker_running,
        "docker_compose_ok": compose_ok,
        "docker_compose_version": compose_version,
        "profiles": profiles_report,
        "input_apks": input_apks,
        "existing_apps": existing_apps,
        "output_apks": output_apks,
        "output_bundles": output_bundles,
        "next_action": next_action,
    }

    print(json.dumps(result, indent=2))
    return 0 if status == "ready" else 2


if __name__ == "__main__":
    raise SystemExit(main())
