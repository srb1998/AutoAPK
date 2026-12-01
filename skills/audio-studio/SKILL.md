# AutoAPK Full Audio Studio Skill (v3.2 — Quality-First Auto-Routing)

Never ship silent games or raw harsh `numpy` sine-wave beeps. Never force the user to type Docker `--profile` flags—select the highest-quality audio stack automatically using `scripts/doctor.py`.

## Automatic Engine Selection (MANDATORY)
Before generating game audio, run `python scripts/doctor.py` and inspect `recommended_routing.music_engine` and `gpu.available`:
1. **`acestep_music_profile_gpu`** (`music` profile installed + NVIDIA GPU): Automatically use **Tier 3 (ACE-Step 1.5)** with `--gpus all` for studio-grade original music.
2. **`acestep_music_profile_cpu`** (`music` profile installed, CPU-only): Automatically use **Tier 3 (ACE-Step 1.5)** without `--gpus all` (keep `--duration 30` for faster CPU generation).
3. **`offer_music_profile_once_gpu`** (`music` profile not installed yet, NVIDIA GPU detected): Ask the user **once** whether they want to pull `music-studio` (`docker compose --profile music pull`) for studio AI music or use fast FluidSynth now.
4. **`fluidsynth_toolkit`** (default CPU-only fallback): Automatically use **Tier 2 (FluidSynth MIDI-to-OGG)** via `compose_bgm.py` with zero extra downloads.
5. **Sound Effects (Always):** Always use **Tier 1 (CC0 Mastered SFX)** via `fetch_sfx.py` for UI clicks, hits, jumps, and impacts.

---

## Tier 1: Real Mastered Sound Effects (CC0 SFX Packs — Default in `toolkit`)
Use `scripts/fetch_sfx.py` to pull free Public Domain (CC0) SFX packs directly into `assets/audio/`:
```bash
docker compose run --rm toolkit python /app/scripts/fetch_sfx.py list
docker compose run --rm toolkit python /app/scripts/fetch_sfx.py get impact-sounds --out /work/apps/<game>/assets/audio/sfx --limit 20
docker compose run --rm toolkit python /app/scripts/fetch_sfx.py get interface-sounds --out /work/apps/<game>/assets/audio/ui --limit 15
```

## Tier 2: Original Looping MIDI Music via FluidSynth (Zero GPU — Default in `toolkit`)
Write a multi-track JSON score (`bpm`, `tracks` with General MIDI program numbers, channel `9` for drums) or use a preset (`synthwave`, `arcade`, `ambient`) and render it to loudness-normalized `.ogg`:
```bash
docker compose run --rm toolkit python /app/scripts/compose_bgm.py \
  --preset synthwave --bars 8 --out /work/apps/<game>/assets/audio/bgm.ogg
```
Or pass your custom composition:
```bash
docker compose run --rm toolkit python /app/scripts/compose_bgm.py \
  --score /work/apps/<game>/tools/bgm_score.json --out /work/apps/<game>/assets/audio/bgm.ogg
```

## Tier 3: Studio-Grade AI Music via ACE-Step 1.5 (Optional `--profile music`)
When `profiles.music.installed` is `true` (or the user opts in for studio music):
```bash
# With NVIDIA GPU:
docker compose --profile music run --rm --gpus all music-studio \
  python /app/scripts/generate_music.py \
  --prompt "dark synthwave night driving instrumental, punchy bass, neon atmosphere" \
  --bpm 126 --duration 45 --out /work/apps/<game>/assets/audio/bgm.ogg

# CPU-only fallback:
docker compose --profile music run --rm music-studio \
  python /app/scripts/generate_music.py \
  --prompt "dark synthwave night driving instrumental, punchy bass, neon atmosphere" \
  --bpm 126 --duration 30 --out /work/apps/<game>/assets/audio/bgm.ogg
```

## Mixing & Mobile Rules
- Keep BGM volume around `-8 dB` to `-10 dB` (or `0.45` gain in WebAudio) so SFX always cut through clearly.
- Always provide a visible Mute button persisted to save storage (`user://save.json` or `localStorage`).
- Always pause/suspend audio cleanly when the app is backgrounded (`NOTIFICATION_APPLICATION_PAUSED` or `visibilitychange`).
