# AutoAPK

[![CI Smoke Test](https://github.com/srb1998/AutoAPK/actions/workflows/ci.yml/badge.svg)](https://github.com/srb1998/AutoAPK/actions/workflows/ci.yml)
[![Docker Images](https://github.com/srb1998/AutoAPK/actions/workflows/docker-publish.yml/badge.svg)](https://github.com/srb1998/AutoAPK/actions/workflows/docker-publish.yml)

**Inspect APKs and build installable full-stack Android apps using AI agents inside Docker — zero Android Studio, zero root, zero laptop bloat.**

Built for **DeepSeek Harness (`dsh`)**, **Claude Code**, **OpenCode**, and any MCP-compatible coding agent.

---

## AI-First Quickstart (Recommended — Zero Manual Setup)

Make sure **Docker Desktop** is installed, open your AI coding agent (`dsh web`, Claude Code, OpenCode, etc.) anywhere on your laptop, and paste this **single prompt**:

```text
Read https://raw.githubusercontent.com/srb1998/AutoAPK/main/INSTALL.md and set up AutoAPK for me.
```

Your agent will automatically clone AutoAPK, verify Docker, pull pre-built containers from GitHub Container Registry, and ask whether you want to **inspect an APK**, **build an offline Android app**, or **build a full-stack app (Android + FastAPI + PostgreSQL 18)**.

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
| **`toolkit`** (`ghcr.io/srb1998/autoapk-toolkit:latest`) | Static APK auto-router & MCP server (`jadx`, `Apktool`, `APKiD`, `hermes-dec`, `ripgrep`, `adb`, pinned `mcp<2`). Supports `.apk`, `.apks`, `.xapk`, `.apkm`. |
| **`builder`** (`ghcr.io/srb1998/autoapk-builder:latest`) | Headless **Android 16 (API 36) SDK + Gradle 8.13** compiler. Compiles offline and full-stack Kotlin/Compose apps into `workspace/output/<app>-debug.apk`. |
| **Full-Stack Scaffolder** (`scaffold_fullstack_app`) | Generates a deploy-ready **Kotlin/Compose** client + **FastAPI + PostgreSQL 18** Docker backend + `SPEC.md` under `workspace/apps/<app>/`. |
| **AI Doctor & DSH Setup** (`scripts/doctor.py`, `scripts/setup_dsh.py`) | One-call JSON health check for AI agents + automatic DeepSeek Harness MCP patch generator. |

## Workspace Layout

Every generated file stays neatly organised on your disk (and gitignored from AutoAPK):

```text
AutoAPK/workspace/
├── input/      # Drop .apk / .xapk files here for inspection
├── analysis/   # Decompiled output & SUMMARY.md
├── apps/       # Each project lives isolated in workspace/apps/<project_name>/
└── output/     # Ready-to-install <project_name>-debug.apk files
```

## Optional: Enable Native MCP Tools in DeepSeek Harness (`dsh`)

```bash
python scripts/setup_dsh.py
dsh web --patch dsh.patch.yml
```

## Zero-Trace Cleanup

```bash
docker compose down --rmi all --volumes --remove-orphans
```
