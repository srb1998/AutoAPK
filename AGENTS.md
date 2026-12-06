# AGENTS.md — Operating Manual for AI Coding Agents (AutoAPK v3.3)

This repository (**AutoAPK**) is an AI-first, Dockerized Android static inspection and full-stack app factory.
- **No Android Studio required** (headless Android 16 / API 36 SDK + Gradle 8.13 inside `builder`).
- **No root or host bloat** (all inspection tools run inside `toolkit`; all app backends run in isolated Docker Compose stacks).
- **Flagship UI/UX by default** (spring motion, real Android haptics, Material 3 Expressive craft, custom Adaptive Vector Logo, and Splash Screen).

## First-Run Onboarding Protocol (MANDATORY)
Whenever a user starts a new session with a greeting or setup request (`hi`, `start`, `setup`, `help`, or similar):
1. Run `python scripts/doctor.py` (or `python3 scripts/doctor.py`).
2. Follow the JSON `"next_action"` field:
   - If `"docker_missing"` or `"docker_not_running"`, pause and give the user a 1-line instruction to start Docker Desktop, then wait.
   - If `"needs_images"`, run `docker compose pull` (fallback: `docker compose build`) and re-run `scripts/doctor.py`.
   - Once `"status": "ready"`:
     - If `input_apks` is non-empty, ask if they want to inspect the detected APK(s).
     - Otherwise, present the 3-option menu:
       1. **Inspect an App** (upload `.apk`/`.apks`/`.xapk`/`.apkm`, share a local path, or paste a direct/F-Droid/Play Store URL)
       2. **Build an Offline Android App** (Kotlin + Jetpack Compose + Motion/Haptics/Logo)
       3. **Build a Full-Stack App** (Kotlin/Compose + FastAPI + PostgreSQL 18)

## Golden Rules
- **Zero host pollution:** Never install `jadx`, `apktool`, Android SDK, Gradle, or Postgres directly on the user's laptop. Always run inspection in `toolkit`, compilation in `builder`, and app backends via each app's `backend/docker-compose.yml`.
- **Always use the right compose file:** If your shell working directory is outside the repo root, always pass `-f <AUTOAPK_DIR>/docker-compose.yml`.
- **Project isolation:** Every app you build must live strictly in its own folder under `workspace/apps/<project_name>/` (never in the repo root or mixed with another app). Because `workspace/apps/*` is gitignored by AutoAPK, initialise a separate Git repo inside `workspace/apps/<project_name>/` whenever the user wants independent version control for that app.
- **Mandatory UI/UX Craft (No Basic Slop):** Before coding any Android app, you MUST read `skills/android-ui-craft/SKILL.md` and `skills/logo-design/SKILL.md`, write `workspace/apps/<app_name>/DESIGN.md`, customize the adaptive vector icon, and use `ui/UiFeedback.kt` (`bouncyClick`, `ExpressiveMotion`, `AppHaptics`).
- **Authorized & clean-room only:** Only analyse the user's own apps, open-source APKs, or practice apps (e.g., OWASP UnCrackable). Always write 100% original Kotlin/Compose code, UI, and assets with genuine user value.
- **Keep Git clean:** Never commit `.apk` files, `.env` secrets, `workspace/analysis/`, `workspace/apps/`, or `workspace/output/` into the AutoAPK repository.

## Workflow A: Inspecting an App (File Upload, Local Path, or URL)
Never ask the user to manually drag files into `workspace/input/`. Accept any of the following directly from the user:
1. **Uploaded file or local file path** (`.apk`, `.apks`, `.xapk`, `.apkm`): Copy the file into `<AUTOAPK_DIR>/workspace/input/` yourself, then run:
   ```bash
   docker compose run --rm toolkit python /app/router/inspect_apk.py /work/input/<filename>
   ```
2. **Direct URL / GitHub Release / F-Droid / Play Store URL:** Pass the URL straight to `inspect_apk.py`:
   ```bash
   docker compose run --rm toolkit python /app/router/inspect_apk.py "<URL>"
   ```
3. **Play Store-only apps:** If `inspect_apk.py` reports that Google Play blocks anonymous downloads, offer to pull the installed APK via USB (`adb`) or let the user upload/link the `.apk`/`.apks`/`.xapk` directly in chat.
4. Read `workspace/analysis/<app>/SUMMARY.md` and `analysis_report.json` first, then search relevant files (`resources/AndroidManifest.xml`, `jadx_src/`) and summarise the screens, permissions, and architecture before proposing a clean-room build.

## Workflow B: Building an Offline Utility App
1. Read `skills/android-ui-craft/SKILL.md` and `skills/logo-design/SKILL.md`.
2. Scaffold with:
   ```bash
   docker compose run --rm toolkit python -c "import sys; sys.path.insert(0, '/app/mcp'); import server; print(server.scaffold_android_app('<app_name>', '<package_name>'))"
   ```
3. Write `workspace/apps/<app_name>/DESIGN.md`, customize the adaptive icon (`ic_launcher_foreground.xml`, `ic_launcher_background.xml`, `ic_launcher_monochrome.xml`, `themes.xml`), and verify it with `python scripts/audit_icon.py workspace/apps/<app_name>`.
4. Implement polished Kotlin + Jetpack Compose screens using `ui/UiFeedback.kt` (`AppHaptics`, `bouncyClick`, `ExpressiveMotion`) and `Icons.Rounded.*`.
5. Compile the installable APK:
   ```bash
   docker compose run --rm builder /app/scripts/build_apk.sh <app_name>
   ```
6. Tell the user the finished APK is ready at `workspace/output/<app_name>-debug.apk`.

## Workflow C: Building a Full-Stack App (Android + FastAPI + PostgreSQL 18)
1. Read `skills/android-ui-craft/SKILL.md` and `skills/logo-design/SKILL.md`.
2. Scaffold with:
   ```bash
   docker compose run --rm toolkit python -c "import sys; sys.path.insert(0, '/app/mcp'); import server; print(server.scaffold_fullstack_app('<app_name>', '<package_name>'))"
   ```
   This creates:
   - `workspace/apps/<app_name>/SPEC.md`
   - `workspace/apps/<app_name>/android/` (Kotlin + Compose + `UiFeedback.kt` + Adaptive Icon + Splash Screen + OkHttp + `BuildConfig.API_BASE_URL`)
   - `workspace/apps/<app_name>/backend/` (FastAPI + SQLAlchemy + PostgreSQL 18 Docker Compose stack)
3. Update `SPEC.md`, write `DESIGN.md`, customize the adaptive icon (run `python scripts/audit_icon.py workspace/apps/<app_name>`), implement database models in `backend/app/models.py`, and add REST endpoints in `backend/app/main.py`.
4. Implement polished Android UI and API calls in `android/`.
5. Start and verify the backend locally:
   ```bash
   cd workspace/apps/<app_name>/backend && docker compose up --build -d
   ```
   Verify `GET http://localhost:8000/health` returns `"status": "ok"`.
6. Compile the APK (`build_apk.sh` auto-detects `android/` inside full-stack apps):
   ```bash
   docker compose run --rm builder /app/scripts/build_apk.sh <app_name>
   ```
7. Output APK is saved to `workspace/output/<app_name>-debug.apk`.

## Play Store Release Builds (Signed `.apk` + Signed `.aab` + 16 KB Check)
When the user wants a Play Store release bundle (or a signed, R8-shrunk release APK):
```bash
docker compose run --rm builder /app/scripts/build_apk.sh <app_name> playstore
```
- Also supports individual modes: `debug` (default), `release` (signed `.apk`), `aab` (signed `.aab`), or `playstore` (both signed `.apk` and `.aab`).
- Automatically creates a local upload keystore in gitignored `workspace/keys/<app_name>-upload.jks` if one does not exist, enables R8 shrinking/obfuscation, and runs `scripts/check_16kb.py` to verify Google Play 16 KB page-size compliance.
- **Keystore safety:** Never commit `workspace/keys/` to Git, and remind the user to back up their `.jks` + `-signing.properties` files safely before uploading to Google Play Console.

## Workflow D: Building an Offline Web-Game Wrapper
Compiles with the existing `builder` image (no extra images needed):
1. Read `skills/android-ui-craft/SKILL.md` and `skills/logo-design/SKILL.md`.
2. Scaffold with:
   ```bash
   docker compose run --rm toolkit python -c "import sys; sys.path.insert(0, '/app/mcp'); import server; print(server.scaffold_webgame_app('<game_name>', '<package_name>', 'portrait'))"
   ```
3. Build or remix the game inside `workspace/apps/<game_name>/app/src/main/assets/web/` (bundle all JS/3D/audio locally—no remote CDNs; wire `window.AndroidHaptics`).
4. Audit the adaptive icon (`python scripts/audit_icon.py workspace/apps/<game_name>`) and compile:
   ```bash
   docker compose run --rm builder /app/scripts/build_apk.sh <game_name> debug
   # Or Play Store signed APK + AAB:
   docker compose run --rm builder /app/scripts/build_apk.sh <game_name> playstore
   ```

## Automatic Universal MCP Setup (Any Coding Agent)
Users should **never** have to paste manual setup instructions or edit MCP JSON/YAML files themselves. Whenever a user says *"set up MCP"*:
```bash
python scripts/setup_mcp.py
```
- Automatically writes **`.mcp.json`** (standard MCP JSON for **Claude Code, Cursor, Windsurf, OpenCode, Cline**, etc.) and **`dsh.patch.yml`** (for **DeepSeek Harness**) for the `autoapk` server.
- Remind the user to reload their agent once if MCP tools need a fresh session to load.

## Docker Services Reference (Auto-Discovered by `scripts/doctor.py`)
Run `python scripts/doctor.py` to inspect which images are installed, and pull only when needed:

| Service | Purpose | Pull Command |
|---|---|---|
| `toolkit` | APK inspection, analysis, MCP server, icon audit, 16 KB page-size check | `docker compose pull` |
| `builder` | Kotlin/Compose APK builds, signed releases, Play Store `.aab` bundles | `docker compose pull` |

## Device QA
- **Automated Device Crash Check (`scripts/test_on_device.py`):** If the user has an Android phone connected via USB or Wireless ADB, verify the compiled APK before handing it off:
  ```bash
  python scripts/test_on_device.py workspace/output/<app_name>-debug.apk --package <package_name>
  ```
