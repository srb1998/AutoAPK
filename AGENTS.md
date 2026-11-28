# AGENTS.md — Instructions for AI Coding Agents

This repository (`android-workbench`) is an end-to-end, Dockerized workbench for:
1. **Static APK inspection** (authorized, open-source, or practice apps only) via `toolkit`.
2. **Offline Android app development** (`scaffold_android_app`) and **Full-Stack app development** (`scaffold_fullstack_app` — Kotlin/Compose + FastAPI + PostgreSQL 18) compiled headlessly via `builder` (**no Android Studio required**).

## Golden Rules
- **Zero host pollution:** Never install reverse-engineering tools, Android SDKs, Gradle, or Postgres globally on the host machine. Always run inspection in `toolkit`, APK builds in `builder`, and app backends via each app's own `backend/docker-compose.yml`.
- **Authorized & clean-room only:** Only analyse your own apps, open-source APKs, or practice apps (e.g., OWASP UnCrackable). Build 100% original UI, assets, and code with genuine user value.
- **Keep Git clean:** Never commit `.apk` files, `.env` secrets, `workspace/analysis/`, or `workspace/output/`.
- **Project isolation:** Every app you build must live strictly in its own folder under `workspace/apps/<project_name>/` (never in the repo root or mixed with another app). Because `workspace/apps/*` is gitignored by `android-workbench`, initialise a separate Git repo inside `workspace/apps/<project_name>/` whenever the user wants independent version control for that app.

## Workflow A: Inspecting an APK
1. Place the target `.apk`, `.apks`, `.xapk`, or `.apkm` in `workspace/input/`.
2. Run the auto-router:
   ```bash
   docker compose run --rm toolkit python /app/router/inspect_apk.py /work/input/<app>.apk
   ```
3. Read `workspace/analysis/<app>/SUMMARY.md` and `analysis_report.json` first.
4. Search only relevant files (`resources/AndroidManifest.xml`, `jadx_src/`) and draft a high-level feature spec before writing new code.

## Workflow B: Building an Offline Utility App
1. Scaffold with `scaffold_android_app(app_name, package_name)` (creates `workspace/apps/<app_name>/`).
2. Implement original Kotlin + Jetpack Compose screens and local storage.
3. Compile the APK:
   ```bash
   docker compose run --rm builder /app/scripts/build_apk.sh <app_name>
   ```

## Workflow C: Building a Full-Stack App (Android + FastAPI + PostgreSQL 18)
1. Scaffold with `scaffold_fullstack_app(app_name, package_name, api_base_url)`:
   - Creates `workspace/apps/<app_name>/SPEC.md`
   - Creates `workspace/apps/<app_name>/android/` (Kotlin + Compose + OkHttp + `BuildConfig.API_BASE_URL`)
   - Creates `workspace/apps/<app_name>/backend/` (FastAPI + SQLAlchemy + PostgreSQL 18 Docker Compose stack)
2. Update `SPEC.md`, implement database models in `backend/app/models.py`, and add REST endpoints in `backend/app/main.py`.
3. Implement matching Android UI and API calls in `android/`.
4. Test the backend locally:
   ```bash
   cd workspace/apps/<app_name>/backend && docker compose up --build -d
   ```
5. Compile the APK (`build_apk.sh` auto-detects `android/` inside full-stack apps):
   ```bash
   docker compose run --rm builder /app/scripts/build_apk.sh <app_name>
   ```
6. Output APK is saved to `workspace/output/<app_name>-debug.apk`.
