# 3D Assets, Headless Blender & Sprite-Stacking Skill (AutoAPK v3.1)

**Golden Rule for 3D Quality:** Never sculpt hero cars, characters, or creatures blindly from raw `bpy` boxes. Download real CC0 / CC-BY-4.0 3D models first, and use headless Blender for **cleanup, scaling, pivot-fixing, decimation, modular props, and `gltfpack` compression**.

## 1. Free CC0 3D Packs (Kenney.nl — Commercial-Safe, No Attribution Required)
```bash
docker compose run --rm toolkit python /app/scripts/fetch_sfx.py get car-kit-3d --out /work/apps/<game>/assets/models
```

## 2. Free CC-BY-4.0 3D Models (`scenario-labs/3d-collection` on Hugging Face)
```bash
docker compose run --rm toolkit python /app/scripts/fetch_3d_asset.py search "car"
docker compose run --rm toolkit python /app/scripts/fetch_3d_asset.py download "<repo_path>" --out /work/apps/<game>/assets/models
```

## 3. Headless Blender Mesh Cleanup, Modular Kits & `gltfpack` (`--profile games`)
Normalize bottom-center pivot, scale to exact meters, decimate to mobile triangle budget (`<= 4000` tris), compress with `gltfpack -cc`, and render a 512×512 CPU Cycles preview:
```bash
docker compose --profile games run --rm blender-studio \
  blender -b --python /app/scripts/blender_asset.py -- \
  optimize --input /work/apps/<game>/raw.glb --output /work/apps/<game>/assets/models/hero.glb --max-tris 4000 --target-height 1.4 --preview /work/output/hero_preview.png
```

## 4. Fake-3D Pixel Art (`sprite_stack.py`, Zero GPU)
Turn stacked 2D slice PNG layers into crisp 16-direction rotatable fake-3D sprite sheets inside `toolkit`:
```bash
docker compose run --rm toolkit python /app/scripts/sprite_stack.py \
  --layers-dir /work/apps/<game>/slices --out-dir /work/apps/<game>/assets/sprites --name player_car --directions 16
```
