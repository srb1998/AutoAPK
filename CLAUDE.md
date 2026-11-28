# AGENTS.md — Operating Manual for AI Coding Agents (AutoAPK)

This repository (**AutoAPK**) is an AI-first, Dockerized Android static inspection and full-stack app factory.
- **No Android Studio required** (headless Android 16 / API 36 SDK + Gradle 8.13 inside `builder`).
- **No root or host bloat** (all inspection tools run inside `toolkit`; all app backends run in isolated Docker Compose stacks).

## First-Run Onboarding Protocol (MANDATORY)
Whenever a user starts a new session with a greeting or setup request (`hi`, `start`, `setup`, `help`, or similar):
1. Run `python scripts/doctor.py` (or `python3 scripts/doctor.py`).
2. Follow the JSON `"next_action"` field:
   - If `"docker_missing"` or `"docker_not_running"`, pause and give the user a 1-line instruction to start Docker Desktop, then wait.
   - If `"needs_images"`, run `docker compose pull` (fallback: `docker compose build`) and re-run `scripts/doctor.py`.
   - Once `"status": "ready"`:
     - If `input_apks` is non-empty, ask if they want to inspect the detected APK(s).
     - Otherwise, present the 3-option menu:
       1. **Inspect an APK** (drop `.apk`/`.xapk` into `workspace/input/`)
       2. **Build an Offline Android App** (Kotlin + Jetpack Compose)
       3. **Build a Full-Stack App** (Kotlin/Compose + FastAPI + PostgreSQL 18)

## Golden Rules
- **Zero host pollution:** Never install `jadx`, `apktool`, Android SDK, Gradle, or Postgres directly on the user's laptop. Always run inspection in `toolkit`, compilation in `builder`, and app backends via each app's `backend/docker-compose.yml`.
- **Always use the right compose file:** If your shell working directory is outside the repo root, always pass `-f <AUTOAPK_DIR>/docker-compose.yml`.
- **Project isolation:** Every app you build must live strictly in its own folder under `workspace/apps/<project_name>/` (never in the repo root or mixed with another app). Because `workspace/apps/*` is gitignored by AutoAPK, initialise a separate Git repo inside `workspace/apps/<project_name>/` whenever the user wants independent version control for that app.
- **Authorized & clean-room only:** Only analyse the user's own apps, open-source APKs, or practice apps (e.g., OWASP UnCrackable). Always write 100% original Kotlin/Compose code, UI, and assets with genuine user value.
- **Keep Git clean:** Never commit `.apk` files, `.env` secrets, `workspace/analysis/`, `workspace/apps/`, or `workspace/output/` into the AutoAPK repository.

## Workflow A: Inspecting an APK
1. Ensure the target `.apk`, `.apks`, `.xapk`, or `.apkm` is in `workspace/input/`.
2. Run the auto-router inside `toolkit`:
   ```bash
   docker compose run --rm toolkit python /app/router/inspect_apk.py /work/input/<app>.apk
   ```
3. Read `workspace/analysis/<app>/SUMMARY.md` and `analysis_report.json` first.
4. Search only relevant files (`resources/AndroidManifest.xml`, `jadx_src/`) and summarise the screens, permissions, and architecture for the user before proposing a clean-room build.

## Workflow B: Building an Offline Utility App
1. Scaffold with:
   ```bash
   docker compose run --rm toolkit python -c "import sys; sys.path.insert(0, '/app/mcp'); import server; print(server.scaffold_android_app('<app_name>', '<package_name>'))"
   ```
2. Implement original Kotlin + Jetpack Compose screens and local storage inside `workspace/apps/<app_name>/`.
3. Compile the installable APK:
   ```bash
   docker compose run --rm builder /app/scripts/build_apk.sh <app_name>
   ```
4. Tell the user the finished APK is ready at `workspace/output/<app_name>-debug.apk`.

## Workflow C: Building a Full-Stack App (Android + FastAPI + PostgreSQL 18)
1. Scaffold with:
   ```bash
   docker compose run --rm toolkit python -c "import sys; sys.path.insert(0, '/app/mcp'); import server; print(server.scaffold_fullstack_app('<app_name>', '<package_name>'))"
   ```
   This creates:
   - `workspace/apps/<app_name>/SPEC.md`
   - `workspace/apps/<app_name>/android/` (Kotlin + Compose + OkHttp + `BuildConfig.API_BASE_URL`)
   - `workspace/apps/<app_name>/backend/` (FastAPI + SQLAlchemy + PostgreSQL 18 Docker Compose stack)
2. Update `SPEC.md`, implement database models in `backend/app/models.py`, and add REST endpoints in `backend/app/main.py`.
3. Implement matching Android UI and API calls in `android/`.
4. Start and verify the backend locally:
   ```bash
   cd workspace/apps/<app_name>/backend && docker compose up --build -d
   ```
   Verify `GET http://localhost:8000/health` returns `"status": "ok"`.
5. Compile the APK (`build_apk.sh` auto-detects `android/` inside full-stack apps):
   ```bash
   docker compose run --rm builder /app/scripts/build_apk.sh <app_name>
   ```
6. Output APK is saved to `workspace/output/<app_name>-debug.apk`.
