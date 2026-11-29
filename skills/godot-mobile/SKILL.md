# Godot 4 Mobile Game Engineering Skill (AutoAPK Phase 2)

Read this skill **before** writing GDScript or scenes for any native Android game in AutoAPK.

## 1. Engine & Performance Budgets (Locked 60 FPS on Android)
- **Renderer:** Use `mobile` (Vulkan Mobile) for stylized 3D & rich 2D games, or `gl_compatibility` when targeting older low-end phones.
- **Draw-call & triangle budgets (mobile):**
  - 3D stylized characters/vehicles: **1,500 – 5,000 triangles**
  - 3D props: **100 – 1,500 triangles**
  - Keep active scene draw calls under **100–150**; merge static modular tiles or use `MultiMeshInstance3D` for repeated scenery.
  - Compress all `.glb` assets with `gltfpack -cc` before importing into Godot.
- **Display scaling:** Keep `window/stretch/mode="canvas_items"` and `window/stretch/aspect="expand"`, and anchor HUD controls with `Control` containers inside safe margins (`MarginContainer`) so notches and gesture bars never clip buttons.

## 2. Game Feel ("Juice") — Never Ship Stiff Prototypes
Apply proven patterns from `gamedev-skills/awesome-gamedev-agent-skills` (if installed locally or adapted directly):
- **Responsive controls:** Add **input buffering** (100–120ms) and **coyote time** (80–120ms) for platformers; smooth thumbstick/drag deadzones for touch controls.
- **Tactile feedback:** Trigger `Input.vibrate_handheld(20)` on hits, pickups, jumps, and button clicks (keep durations crisp: 15–35ms).
- **Visual punch:** Pair impacts with brief **hitstop** (30–50ms), subtle **camera trauma/screen shake**, particle bursts (`GPUParticles2D`/`CPUParticles2D`), and springy `Tween` UI transitions (`Tween.TRANS_BACK` / `Tween.EASE_OUT`).
- **Audio:** Always include distinct sound effects (procedural WAV or CC0 OGG) for jump/shoot, hit, score, and game over.

## 3. Clean Architecture & Stability
- Separate `scenes/` (Main, Player, Enemy, HUD), `scripts/` (GDScript with static typing `var speed: float = 300.0`), and `assets/` (models, sprites, audio).
- Never crash on missing nodes or null references; validate `@onready` paths and handle `NOTIFICATION_APPLICATION_PAUSED` to auto-pause gameplay cleanly when the player switches apps.
- Save high scores / progress safely to `user://save.json`.

## 4. Headless Export & Play Store Packaging
- Debug APK:
  ```bash
  docker compose --profile games run --rm godot-builder /app/scripts/build_godot.sh <game_name> debug
  ```
- Signed Play Store `.apk` + `.aab` (includes automatic keystore + 16 KB alignment check):
  ```bash
  docker compose --profile games run --rm godot-builder /app/scripts/build_godot.sh <game_name> playstore
  ```
