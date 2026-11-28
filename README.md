# android-workbench

An end-to-end, zero-bloat **Dockerized Android static inspection and full-stack app factory**, built for AI coding agents (**DeepSeek Harness**, **Claude Code**, **OpenCode**, and MCP-compatible harnesses).

> **No Android Studio, no root, zero laptop clutter:** Inspect APKs in `toolkit`, scaffold **Kotlin/Compose + FastAPI + PostgreSQL 18** full-stack apps, and compile installable `.apk` files headlessly in `builder`.

## Architecture
1. **`toolkit` (`Dockerfile`)**: Static APK inspector & MCP server (`jadx`, `Apktool`, `APKiD`, `hermes-dec`, `ripgrep`, `adb`, pinned `mcp<2`). Handles `.apk` and split archives (`.apks`, `.xapk`, `.apkm`).
2. **`builder` (`Dockerfile.builder`)**: Headless Android 16 (API 36) SDK + Gradle 8.13 compiler. Compiles both offline apps (`workspace/apps/<name>/`) and full-stack apps (`workspace/apps/<name>/android/`) into `workspace/output/<name>-debug.apk`.
3. **Self-Hosted Backend Template (`scaffold_fullstack_app`)**: Generates a deploy-ready **FastAPI + PostgreSQL 18** Docker stack inside `workspace/apps/<name>/backend/` wired to your Android app via `BuildConfig.API_BASE_URL`.

## Quickstart

### 1. Build Containers (One-Time)
```bash
docker compose build
```

### 2. Inspect an APK
Drop an authorised or practice APK into `workspace/input/sample.apk`:
```bash
docker compose run --rm toolkit python /app/router/inspect_apk.py /work/input/sample.apk
```

### 3. Scaffold & Run a Full-Stack App (Android + FastAPI + PostgreSQL 18)
```bash
# 1) Scaffold android/ + backend/ + SPEC.md
docker compose run --rm toolkit python -c "import sys; sys.path.insert(0, '/app/mcp'); import server; print(server.scaffold_fullstack_app('my-fullstack-app', 'com.example.myfullstack'))"

# 2) Start the self-hosted FastAPI + PostgreSQL 18 backend
cd workspace/apps/my-fullstack-app/backend
docker compose up --build -d

# 3) Compile the installable Android APK (back in repo root)
cd ../../../..
docker compose run --rm builder /app/scripts/build_apk.sh my-fullstack-app
```
Your installable APK is saved at `workspace/output/my-fullstack-app-debug.apk`.
- On an **Android Emulator**, `http://10.0.2.2:8000` connects directly to your laptop's FastAPI server.
- On a **real unrooted phone** over Wi-Fi, set `API_BASE_URL` in `android/app/build.gradle.kts` to `http://<YOUR_LAPTOP_LAN_IP>:8000` (or your deployed VPS HTTPS URL) and rebuild.

## Zero-Trace Cleanup
```bash
docker compose down --rmi all --volumes --remove-orphans
```
