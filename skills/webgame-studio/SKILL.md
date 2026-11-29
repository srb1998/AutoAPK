# Fast Offline Web-Game Wrapper Skill (OpenGame / Three.js / HTML5)

Use this skill when building **9:16 hyper-casual, arcade, or Three.js mini-games** (or remixing templates from `nexu-io/opengame`) packaged into a fast, zero-delay Android `.apk` and Play Store `.aab`.

## 1. Zero-Delay Offline Architecture (Already Pre-Wired)
Every app created with `scaffold_webgame_app` serves `app/src/main/assets/web/` locally via Android's **`WebViewAssetLoader`** at `https://appassets.androidplatform.net/assets/index.html`:
- **Zero network dependency:** Never load remote CDN scripts (`unpkg.com`, `cdn.jsdelivr.net`) inside `index.html`—bundle any JS library (like Three.js) locally under `assets/web/lib/` so the game boots offline in ~1 second.
- **Hardware-accelerated WebGL2 & Canvas:** `MainActivity.kt` already enables hardware acceleration, immersive sticky fullscreen, and `FLAG_KEEP_SCREEN_ON`.

## 2. Native Android Haptics Bridge (`window.AndroidHaptics`)
Call native phone haptics directly from JavaScript with zero lag (always guard with optional chaining so browser testing works too):
- `window.AndroidHaptics?.tap()` — UI button taps
- `window.AndroidHaptics?.tick()` — score ticks, dial steps, combo steps
- `window.AndroidHaptics?.toggleOn()` / `toggleOff()` — toggles & power-ups
- `window.AndroidHaptics?.confirm()` — level clear / new high score
- `window.AndroidHaptics?.reject()` — collision / damage / game over

## 3. Mobile 9:16 Polish & Performance Budgets
- Prevent unwanted browser gestures: keep `touch-action: none; user-select: none; -webkit-user-select: none;` on `html, body, canvas`.
- Clamp device pixel ratio to `Math.min(window.devicePixelRatio || 1, 2)` on WebGL/Canvas to keep 60fps smooth and prevent overheating.
- Use **WebP textures** and **`gltfpack`-compressed `.glb`** models so total `assets/web/` stays lean (< 15–25 MB) for instant cold starts.
- Handle `document.addEventListener("visibilitychange", ...)` to pause the game loop and mute WebAudio cleanly when backgrounded.

## 4. Build & Play Store Release
Web-Game Wrapper apps compile with the standard `builder` container (no Godot image needed):
```bash
docker compose run --rm builder /app/scripts/build_apk.sh <game_name> debug
docker compose run --rm builder /app/scripts/build_apk.sh <game_name> playstore
```
