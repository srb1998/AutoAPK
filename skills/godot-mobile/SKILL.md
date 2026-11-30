# Godot 4 Mobile Game Engineering & QA Skill (AutoAPK v3.1)

Read this skill **before** writing GDScript or scenes for any native Android game in AutoAPK.

## 1. Mandatory Game State Machine (Zero Accidental Instant Starts)
Every game MUST implement an explicit enum state machine:
```gdscript
enum GameState { MENU, PLAYING, PAUSED, GAME_OVER }
```
- **Start in `GameState.MENU`:** Display a clean title/home overlay with an explicit **`PLAY`** button (`custom_minimum_size >= Vector2(220, 64)`). Never start gameplay from random background taps.
- **Isolate inputs:** Ignore steering/jump/shoot inputs unless `state == GameState.PLAYING`.
- **Game Over safety:** Add a `0.35s` cooldown before enabling the `RETRY` button so frantic taps at death do not accidentally restart or double-trigger.

## 2. Fair Hitboxes & Fair Spawning Invariants (No Ghost Hits, No Impossible Walls)
- **Auto-derive 3D hitboxes from mesh bounds:** Never guess `BoxShape3D` sizes blindly. Compute the imported `.glb` visual AABB at runtime (or measure it via Blender) and shrink the collision box to **75%–80% of visual width/length** so near-misses feel fair and ghost collisions never happen.
- **Guaranteed passable corridor:** In lane/obstacle games, track the previously open lane(s) and enforce minimum Z-spacing (`>= 2.5 × car_length` or `>= 1.1s` travel time at current speed) between waves so consecutive waves never merge into an impossible wall.
- **No pickup-on-hazard overlap:** Reject any collectible spawn within `1.5×` safe clearance of any active hazard.

## 3. Android Crash Prevention (Strict Rules)
- **Always use `call_deferred()` inside physics/collision callbacks:** Never modify `CollisionShape3D.disabled`, remove/free nodes, or reload scenes synchronously inside `_on_area_entered` / `_on_body_entered`.
- **Safe reset without scene-reload crashes:** Reset gameplay state cleanly in place (cancel active `Tween`s, ignore stale timers using a `run_id: int` counter incremented on every reset).
- **Lifecycle safety:** Handle `NOTIFICATION_APPLICATION_PAUSED` to pause gameplay and mute audio cleanly.
- **Headless logic test before export:** Run a quick `godot --headless --script ...` check verifying 200+ spawn waves produce zero impossible walls and zero null/script errors.

## 4. Performance, Audio & Visual Budgets (Locked 60 FPS)
- Use `mobile` renderer (or `gl_compatibility` for older phones), disable real-time directional shadows on mobile, keep draw calls `< 150`, and compress `.glb` models with `gltfpack -cc`.
- Follow `skills/audio-studio/SKILL.md` for real CC0 SFX + FluidSynth/ACE-Step looping BGM—never ship silent or raw beep-only games.
- Anchor HUD inside safe margins (`MarginContainer` with `>= 48px` top padding).
- Save high scores/unlocks to `user://save.json`.

## 5. Headless Export & Device Crash Verification
```bash
docker compose --profile games run --rm godot-builder /app/scripts/build_godot.sh <game_name> debug
docker compose --profile games run --rm godot-builder /app/scripts/build_godot.sh <game_name> playstore
# Optional when a phone is connected via USB/Wireless ADB:
python scripts/test_on_device.py workspace/output/<game_name>-debug.apk --package <package_name>
```
