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
     - Otherwise, present the 4-option menu:
       1. **Inspect an App** (upload `.apk`/`.apks`/`.xapk`/`.apkm`, share a local path, or paste a direct/F-Droid/Play Store URL)
       2. **Build an Offline Android App** (Kotlin + Jetpack Compose + Motion/Haptics/Logo)
       3. **Build a Full-Stack App** (Kotlin/Compose + FastAPI + PostgreSQL 18)
       4. **Build an Android Game** (Godot 4 Native 2D/3D or Fast Offline Web-Game Wrapper)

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

## Workflow D: Building Android Games (Godot 4 Native & Offline Web-Game Wrapper)
Only pull `--profile games` Docker images (`godot-builder`, `blender-studio`) when the user actually asks for a Godot 4 game or headless Blender 3D work—never slow down regular app users.

### Option D1: Fast Offline Web-Game Wrapper (OpenGame / Three.js / 9:16 HTML5 Mini-Games)
Compiles with the existing `builder` image (no Godot image download needed):
1. Read `skills/webgame-studio/SKILL.md`, `skills/logo-design/SKILL.md`, and `skills/3d-assets-and-sprites/SKILL.md`.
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

### Option D2: Native 2D/3D Godot 4 Game (`--profile games`)
1. Read `skills/godot-mobile/SKILL.md` and `skills/3d-assets-and-sprites/SKILL.md`.
2. Ensure the optional game builder image is available:
   ```bash
   docker compose --profile games pull godot-builder || docker compose --profile games build godot-builder
   ```
3. Scaffold with:
   ```bash
   docker compose run --rm toolkit python -c "import sys; sys.path.insert(0, '/app/mcp'); import server; print(server.scaffold_godot_game('<game_name>', '<package_name>', '2d', 'portrait'))"
   ```
4. Implement scenes (`scenes/`), typed GDScript (`scripts/`), and optimized assets (`assets/`).
   - For free CC-BY-4.0 `.glb` models: `docker compose run --rm toolkit python /app/scripts/fetch_3d_asset.py search "<keyword>"`
   - For fake-3D pixel sprite sheets: `docker compose run --rm toolkit python /app/scripts/sprite_stack.py ...`
   - For custom low-poly props or `.glb` decimation + `gltfpack`: `docker compose --profile games run --rm blender-studio blender -b --python /app/scripts/blender_asset.py -- ...`
5. Export APK or signed Play Store AAB:
   ```bash
   docker compose --profile games run --rm godot-builder /app/scripts/build_godot.sh <game_name> debug
   docker compose --profile games run --rm godot-builder /app/scripts/build_godot.sh <game_name> playstore
   ```


## Quality-First Auto-Routing (Zero Manual Profile Selection)
Never make the user memorize `--profile games`, `--profile music`, or engine names. Always inspect `recommended_routing` from `python scripts/doctor.py` and pick the highest-quality installed tool automatically:
- **9:16 Arcade / Hyper-Casual / Three.js Web Games:**
  - If `recommended_routing.web_game` is `opengame_studio_mcp` or `opengame_studio_local`: use **Full OpenGame Studio** (its playtested templates + automated logic/playtest checks) first, then wrap the verified web build offline via `scaffold_webgame_app`.
  - Otherwise (`opengame_template_remix`): shallow-clone `https://github.com/nexu-io/opengame` (skipping Git LFS), remix a proven 9:16 template from `templates/games/`, and wrap it via `scaffold_webgame_app`.
- **Native 2D / 3D Mobile Games:** Use **Godot 4 (`--profile games`)** + CC0/CC-BY-4.0 3D models (`fetch_sfx.py` / `fetch_3d_asset.py`) + headless Blender/`gltfpack` optimization. Pull `godot-builder` automatically on demand if not yet present.
- **Game Music (BGM):** Follow `recommended_routing.music_engine` in `skills/audio-studio/SKILL.md`: use **ACE-Step 1.5 (`--profile music`)** automatically whenever `profiles.music.installed` is `true` (adding `--gpus all` if `gpu.available` is `true`); otherwise default to **FluidSynth (`compose_bgm.py`)** without blocking the user.
- **Sound Effects (SFX):** Always pull mastered **CC0 SFX packs** via `scripts/fetch_sfx.py`—never ship raw `numpy` beeps.


## Automated OpenGame Studio & Universal MCP Setup (Any Coding Agent)
Users should **never** have to paste manual setup instructions or edit MCP JSON/YAML files themselves. Whenever a user says *"enable OpenGame Studio"*, *"set up MCP"*, or wants full OpenGame playtesting:
1. **Install & build OpenGame Studio automatically:**
   ```bash
   python scripts/setup_opengame.py
   ```
   - Checks Node.js `>= 22.18.0` (if older/missing, returns the exact OS upgrade command).
   - Clones `https://github.com/nexu-io/opengame.git` into `../opengame`, runs `npm ci` and `npm run build:studio`, and automatically calls `scripts/setup_mcp.py`.
2. **Generate universal MCP configs anytime:**
   ```bash
   python scripts/setup_mcp.py
   ```
   - Automatically writes **`.mcp.json`** (standard MCP JSON for **Claude Code, Cursor, Windsurf, OpenCode, Cline**, etc.) and **`dsh.patch.yml`** (for **DeepSeek Harness**), wiring both `autoapk` and `opengame` (when installed).
3. **Host OpenGame Studio when running playtests:** Start `npm start` inside `../opengame` (or read `start_studio_cmd` returned by `setup_opengame.py`), and remind the user to reload their agent once if MCP tools need a fresh session to load.

## Docker Profiles Reference (Auto-Discovered by `scripts/doctor.py`)
Users never need to memorize `--profile` flags—run `python scripts/doctor.py` to inspect which profiles are installed, and only pull optional profiles when requested:

| Profile | Services | Purpose | Pull Command |
|---|---|---|---|
| **Core** *(default)* | `toolkit`, `builder` | APK inspection, Kotlin/Compose & full-stack apps, Offline Web-Game Wrapper, FluidSynth MIDI composer, CC0 SFX/3D fetchers, sprite-stacking | `docker compose pull` |
| **`games`** *(optional)* | `godot-builder`, `blender-studio` | Native 2D/3D Godot 4 Android APK/AAB exports + headless Blender optimization & `gltfpack` | `docker compose --profile games pull` |
| **`music`** *(optional)* | `music-studio` | MIT-licensed **ACE-Step 1.5** studio AI music generator (GPU recommended, CPU supported) | `docker compose --profile music pull` |

## Full Audio Studio & Device QA
- **Audio (`skills/audio-studio/SKILL.md`):** Always bundle real audio in games—use `scripts/fetch_sfx.py` (CC0 SFX packs), `scripts/compose_bgm.py` (FluidSynth MIDI-to-OGG, zero GPU), or `--profile music` `scripts/generate_music.py` (ACE-Step 1.5 studio music).
- **Automated Device Crash Check (`scripts/test_on_device.py`):** If the user has an Android phone connected via USB or Wireless ADB, verify the compiled APK before handing it off:
  ```bash
  python scripts/test_on_device.py workspace/output/<app_name>-debug.apk --package <package_name>
  ```
