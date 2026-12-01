# AutoAPK — Automated AI Agent Bootstrap

**Instructions for ANY AI Coding Agent (Claude Code, DeepSeek Harness, Cursor, Windsurf, OpenCode, Cline, Codex, etc.):**
Follow these steps **in order** to set up AutoAPK on the user's machine with zero manual terminal work from the user.

## Step 1: Check Docker First
Run `docker info` via your shell tool.
- **If `docker` is not installed:** Stop immediately, give the user `https://www.docker.com/products/docker-desktop/`, and ask them to reply `"done"` once Docker Desktop is installed and running.
- **If Docker Desktop is not running:** Stop immediately and ask the user to open Docker Desktop, wait for the engine to start, and reply `"done"`.

## Step 2: Locate or Clone `AutoAPK`
Check if `docker-compose.yml` and `scripts/doctor.py` already exist in the current directory or in `./AutoAPK`.
- **If not present:**
  - If `git` is available, run: `git clone https://github.com/srb1998/AutoAPK.git AutoAPK`
  - If `git` is not available, download `https://github.com/srb1998/AutoAPK/archive/refs/heads/main.zip`, extract it, and rename `AutoAPK-main` to `AutoAPK`.
- **Important (Avoid the Working-Directory Trap):** Save the absolute path to the `AutoAPK` folder as `AUTOAPK_DIR` and pass `-f "<AUTOAPK_DIR>/docker-compose.yml"` (or `cd "<AUTOAPK_DIR>"`) on every Docker command.

## Step 3: Run the Health Check (`scripts/doctor.py`)
Run:
```bash
python "<AUTOAPK_DIR>/scripts/doctor.py"
```
(Use `python3` if `python` is unavailable.)

Inspect the JSON output:
- If `"status"` is `"needs_images"`:
  1. First try pulling pre-built images from GitHub Container Registry (fast, ~1–2 mins):
     ```bash
     docker compose -f "<AUTOAPK_DIR>/docker-compose.yml" pull
     ```
  2. If `pull` fails (e.g., offline or registry unreachable), fall back to building locally:
     ```bash
     docker compose -f "<AUTOAPK_DIR>/docker-compose.yml" build
     ```
  3. Re-run `python "<AUTOAPK_DIR>/scripts/doctor.py"` and confirm `"status": "ready"`.

## Step 4: Automatic Universal MCP Configuration
Generate local MCP configs (`.mcp.json` for Claude Code / Cursor / Windsurf / OpenCode / Cline + `dsh.patch.yml` for DeepSeek Harness) in one command:
```bash
python "<AUTOAPK_DIR>/scripts/setup_mcp.py"
```
(Do **not** ask the user to edit JSON/YAML manually. Only mention reloading/restarting their agent if they want native MCP tools active right away.)

## Step 5: Optional Full OpenGame Studio Auto-Setup (Only When Needed)
If the user asks to enable **Full OpenGame Studio** (or wants full automated playtesting for 9:16 web games), run:
```bash
python "<AUTOAPK_DIR>/scripts/setup_opengame.py"
```
This checks Node.js >= 22.18, clones and builds OpenGame Studio next to AutoAPK, and updates `.mcp.json` and `dsh.patch.yml` automatically.

## Step 6: Hand Off to `AGENTS.md` and Greet the User
Read `<AUTOAPK_DIR>/AGENTS.md` in full, then immediately respond to the user with a concise, friendly status message:
- Confirm **AutoAPK is ready** at `<AUTOAPK_DIR>` (no Android Studio or root needed).
- If `input_apks` in `doctor.py` is non-empty, list the APK(s) found and ask if they want to inspect one right now.
- Otherwise, present this 4-option menu and wait for their reply:
  1. **Inspect an App** — Upload an `.apk`/`.apks`/`.xapk`/`.apkm` here, share a file path, or paste an app/download URL.
  2. **Build an Offline Android App** — Describe your app idea in plain English (includes flagship UI/UX, spring motion, haptics, and a custom adaptive logo).
  3. **Build a Full-Stack App (Android + FastAPI + PostgreSQL 18)** — Describe your app idea and I will build the app, API, and database end to end.
  4. **Build an Android Game** — Native 2D/3D Godot 4 game (`--profile games`) or a fast offline Web-Game / OpenGame / Three.js wrapper with native haptics.
