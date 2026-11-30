# AutoAPK Full Audio Studio Skill (v3.1)

Never ship silent games or raw harsh `numpy` sine-wave beeps. Use this 3-tier commercial-safe audio stack inside AutoAPK:

## Tier 1: Real Mastered Sound Effects (CC0 SFX Packs — Default in `toolkit`)
Use `scripts/fetch_sfx.py` to pull free Public Domain (CC0) SFX packs (UI clicks, impacts, crashes, sci-fi engines, arcade power-ups) directly into `assets/audio/`:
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
When the user wants modern, studio-mixed original music (MIT-licensed, commercial-safe for Play Store):
1. Ensure the optional music container is available:
   ```bash
   docker compose --profile music pull music-studio || docker compose --profile music build music-studio
   ```
2. Generate a loudness-normalized `.ogg` soundtrack (add `--gpus all` if an NVIDIA GPU is available):
   ```bash
   docker compose --profile music run --rm music-studio \
     python /app/scripts/generate_music.py \
     --prompt "dark synthwave night driving instrumental, punchy bass, neon atmosphere" \
     --bpm 126 --duration 45 --out /work/apps/<game>/assets/audio/bgm.ogg
   ```

## Mixing & Mobile Rules
- Keep BGM volume around `-8 dB` to `-10 dB` (or `0.45` gain in WebAudio) so SFX always cut through clearly.
- Always provide a visible Mute button persisted to save storage (`user://save.json` or `localStorage`).
- Always pause/suspend audio cleanly when the app is backgrounded (`NOTIFICATION_APPLICATION_PAUSED` or `visibilitychange`).
