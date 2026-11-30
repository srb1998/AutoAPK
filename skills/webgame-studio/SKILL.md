# Fast Offline Web-Game Wrapper Skill (OpenGame / Three.js / HTML5 — v3.1)

Use this skill when building **9:16 hyper-casual, arcade, or Three.js 3D mini-games** (or remixing templates from `nexu-io/opengame`) packaged into a fast, zero-delay Android `.apk` and Play Store `.aab`.

## 1. Zero-Delay Offline Architecture (Already Pre-Wired)
Every app created with `scaffold_webgame_app` serves `app/src/main/assets/web/` locally via Android's **`WebViewAssetLoader`** at `https://appassets.androidplatform.net/assets/web/index.html`:
- **Zero network dependency:** Never load remote CDN scripts (`unpkg.com`, `cdn.jsdelivr.net`) inside `index.html`—bundle Three.js or any library locally under `assets/web/lib/` so the game boots offline in ~1 second.
- **Exact path rule:** Always place the entry `index.html` at `workspace/apps/<game>/app/src/main/assets/web/index.html`.
- **Clean rebuild:** If updating assets, delete `app/build` if needed so Gradle packages fresh web assets.

## 2. Mandatory State Machine & Fair Gameplay Invariants
- **Explicit states (`MENU` → `PLAYING` → `PAUSED` → `GAME_OVER`):** Show a crisp Title/Home overlay with a dedicated **`PLAY`** button; never start gameplay from accidental taps.
- **Safe spawn zone ahead of player:** Never spawn hazards directly on top of or within an unavoidable reaction window (`< 0.65s` travel time) of the player.
- **Zero pickup-on-hazard overlap:** Before placing a collectible, verify it has clear spatial/angular separation from every active hazard on the same lane/ring.
- **Forgiving hitboxes:** Make hazard collision radii **75%–80% of visual size** and collectible radii **115% of visual size** so the game feels crisp and fair.

## 3. Audio & Native Android Haptics Bridge (`window.AndroidHaptics`)
- Use `skills/audio-studio/SKILL.md` to bundle real CC0 `.ogg`/`.wav` SFX and a FluidSynth or ACE-Step `.ogg` BGM loop in `assets/web/audio/` (unlock audio on the first `PLAY` button click, include a Mute button, and suspend audio on `visibilitychange`).
- Wire `window.AndroidHaptics?.tap()`, `tick()`, `toggleOn()`, `toggleOff()`, `confirm()`, and `reject()`.

## 4. Mobile 9:16 Polish & Build
- Keep `touch-action: none; user-select: none; -webkit-user-select: none;` on `html, body, canvas`.
- Clamp `dpr = Math.min(window.devicePixelRatio || 1, 2)` to maintain locked 60fps.
- Compile with the core `builder` image (no Godot image needed):
```bash
docker compose run --rm builder /app/scripts/build_apk.sh <game_name> debug
docker compose run --rm builder /app/scripts/build_apk.sh <game_name> playstore
```
