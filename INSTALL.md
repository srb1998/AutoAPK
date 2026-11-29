# AutoAPK — Automated AI Agent Bootstrap

**Instructions for AI Coding Agents (DeepSeek Harness `dsh`, Claude Code, OpenCode, Cursor, Windsurf):**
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

## Step 4: Optional DeepSeek Harness MCP Setup
Do **not** force MCP setup unless the user asks for MCP tools. If they want MCP in `dsh`, run:
```bash
python "<AUTOAPK_DIR>/scripts/setup_dsh.py"
```
and show them the generated `dsh web --patch ...` command.

## Step 5: Hand Off to `AGENTS.md` and Greet the User
Read `<AUTOAPK_DIR>/AGENTS.md` in full, then immediately respond to the user with a concise, friendly status message:
- Confirm **AutoAPK is ready** at `<AUTOAPK_DIR>` (no Android Studio or root needed).
- If `input_apks` in `doctor.py` is non-empty, list the APK(s) found and ask if they want to inspect one right now.
- Otherwise, present this 4-option menu and wait for their reply:
  1. **Inspect an App** — Upload an `.apk`/`.apks`/`.xapk`/`.apkm` here, share a file path, or paste an app/download URL.
  2. **Build an Offline Android App** — Describe your app idea in plain English (includes flagship UI/UX, spring motion, haptics, and a custom adaptive logo).
  3. **Build a Full-Stack App (Android + FastAPI + PostgreSQL 18)** — Describe your app idea and I will build the app, API, and database end to end.
  4. **Build an Android Game** — Native 2D/3D Godot 4 game (`--profile games`) or a fast offline Web-Game / OpenGame / Three.js wrapper with native haptics.
