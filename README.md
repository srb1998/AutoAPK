# AutoAPK

[![CI Smoke Test](https://github.com/srb1998/AutoAPK/actions/workflows/ci.yml/badge.svg)](https://github.com/srb1998/AutoAPK/actions/workflows/ci.yml)
[![Docker Images](https://github.com/srb1998/AutoAPK/actions/workflows/docker-publish.yml/badge.svg)](https://github.com/srb1998/AutoAPK/actions/workflows/docker-publish.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Inspect APKs (via upload, path, or URL) and build flagship, installable full-stack Android apps using AI agents inside Docker — zero Android Studio, zero root, zero laptop bloat.**

Built for **DeepSeek Harness (`dsh`)**, **Claude Code**, **OpenCode**, and any MCP-compatible coding agent.

---

## AI-First Quickstart (Recommended — Zero Manual Setup)

Make sure **Docker Desktop** is installed, open your AI coding agent (`dsh web`, Claude Code, OpenCode, etc.) anywhere on your laptop, and paste this **single prompt**:

```text
Read https://raw.githubusercontent.com/srb1998/AutoAPK/main/INSTALL.md and set up AutoAPK for me.
```

Your agent will automatically clone AutoAPK, verify Docker, pull pre-built containers from GitHub Container Registry, and ask whether you want to:
1. **Inspect an App** — upload an `.apk`/`.apks`/`.xapk`/`.apkm`, share a local path, or paste a direct/F-Droid/Play Store URL.
2. **Build an Offline Android App** — with Material 3 Expressive UI/UX, spring motion, Android haptics, custom Adaptive Vector Logo, and Splash Screen.
3. **Build a Full-Stack App** — Kotlin/Compose client + self-hosted **FastAPI + PostgreSQL 18** backend.

---

## Manual Quickstart (2 Commands)

If you prefer running commands yourself:

```bash
git clone https://github.com/srb1998/AutoAPK.git && cd AutoAPK
python scripts/doctor.py
```

Follow the `next_action` printed by `doctor.py` (`docker compose pull` or `docker compose build`), then start your AI agent inside the `AutoAPK` folder and type **`start`**.

---

## What's Inside

| Component | Purpose |
|---|---|
| **`toolkit`** (`ghcr.io/srb1998/autoapk-toolkit:latest`) | Static APK auto-router & MCP server (`jadx`, `Apktool`, `APKiD`, `hermes-dec`, `ripgrep`, `adb`, pinned `mcp<2`). Accepts `.apk`, `.apks`, `.xapk`, `.apkm`, or URLs. |
| **`builder`** (`ghcr.io/srb1998/autoapk-builder:latest`) | Headless **Android 16 (API 36) SDK + Gradle 8.13** compiler. Compiles offline and full-stack Kotlin/Compose apps into `workspace/output/<app>-debug.apk`. |
| **Android Craft & Logo Skills** (`skills/`) | Anti-slop UI/UX rules (`android-ui-craft`), Adaptive Vector Icon rules (`logo-design`), plus `scripts/audit_icon.py`. |
| **Pre-Bundled Motion & Haptics Kit** (`UiFeedback.kt`) | Auto-scaffolded into every app: `bouncyClick` spring physics, `AppHaptics` (API-safe native haptics), `material-icons-extended`, `lottie-compose`, `core-splashscreen`, and Adaptive Icons. |
| **Full-Stack Scaffolder** (`scaffold_fullstack_app`) | Generates a deploy-ready **Kotlin/Compose** client + **FastAPI + PostgreSQL 18** Docker backend + `SPEC.md` under `workspace/apps/<app>/`. |
| **Offline Web-Game Wrapper** (`scaffold_webgame_app`) | Generates an offline Android WebView wrapper (local assets, `AndroidHaptics` JS bridge, Play Store R8/AAB support) for 9:16 HTML5 builds. |
| **AI Doctor & Universal MCP Setup** (`scripts/doctor.py`, `scripts/setup_mcp.py`) | One-call JSON health check + automatic `.mcp.json` (Claude Code, Cursor, Windsurf, OpenCode, Cline) and `dsh.patch.yml` (DeepSeek Harness) setup. |

## Docker Services (Core Only)

| Service | What It Unlocks | Command |
|---|---|---|
| `toolkit` | APK inspection, analysis, MCP server, icon audit, 16 KB page-size check | `docker compose pull` |
| `builder` | Kotlin/Compose APK, signed release, and Play Store `.aab` builds | `docker compose pull` |

Run `python scripts/doctor.py` anytime to see installed images and status.

## Workspace Layout

Every generated file stays neatly organised on your disk (and gitignored from AutoAPK):

```text
AutoAPK/workspace/
├── input/      # Staged .apk / .apks / .xapk / .apkm files (handled automatically by the agent)
├── analysis/   # Decompiled output & SUMMARY.md
├── apps/       # Each project lives isolated in workspace/apps/<project_name>/
├── keys/       # Local upload keystores (.jks — gitignored, back up before Play Store upload)
└── output/     # Ready-to-install .apk and Play Store signed .aab bundles
```

## Play Store Release Builds (Signed `.apk` + Signed `.aab`)

Build both a signed, R8-shrunk release `.apk` and a Google Play `.aab` bundle (with automatic local upload keystore creation and 16 KB page-size alignment check):

```bash
docker compose run --rm builder /app/scripts/build_apk.sh <app_name> playstore
```

Outputs land in `workspace/output/<app_name>-release.apk` and `workspace/output/<app_name>-release.aab`.

## Automatic MCP Setup (Works With Any Coding Agent)

AutoAPK works out of the box with **Claude Code, Cursor, Windsurf, OpenCode, Cline, Codex, and DeepSeek Harness (`dsh`)**. Just ask your agent *"set up MCP"*, or run:

```bash
# Generate .mcp.json (all standard MCP agents) + dsh.patch.yml (DeepSeek Harness)
python scripts/setup_mcp.py
```

## Zero-Trace Cleanup

```bash
docker compose down --rmi all --volumes --remove-orphans
```

## License

This project is licensed under the [MIT License](LICENSE). Third-party tools installed inside the Docker images (such as JADX, Apktool, APKiD, and the Android SDK) remain governed by their own respective licenses.
