# 3D Assets, Headless Blender & Sprite-Stacking Skill (AutoAPK Phase 2)

Use these zero-cost, Dockerized asset pipelines to avoid boxy programmer art while keeping Android APKs lightweight and fast.

## 1. Free CC-BY-4.0 3D Models (`scenario-labs/3d-collection`)
Search and download real `.glb` models directly from Hugging Face without any paid API key:
```bash
docker compose run --rm toolkit python /app/scripts/fetch_3d_asset.py search "car"
docker compose run --rm toolkit python /app/scripts/fetch_3d_asset.py download "<repo_path>" --out /work/apps/<game_name>/assets/models
```
- Automatically writes/updates `ATTRIBUTION.md` for CC-BY-4.0 compliance.
- Always inspect and decimate downloaded `.glb` files if they exceed mobile triangle budgets.

## 2. Headless Blender Prop Generation & Mesh Cleanup (`--profile games`)
Use `blender-studio` for stylized low-poly props, modular level kits (walls/tiles on a 2m grid), or optimizing downloaded `.glb`/`.fbx` models:
- **Optimize an existing model + render a quick CPU Cycles preview:**
  ```bash
  docker compose --profile games run --rm blender-studio \
    blender -b --python /app/scripts/blender_asset.py -- \
    optimize --input /work/apps/<game>/raw.glb --output /work/apps/<game>/assets/model.glb --max-tris 4000 --preview /work/output/preview.png
  ```
- **Run a custom `bpy` procedural prop script:**
  ```bash
  docker compose --profile games run --rm blender-studio \
    blender -b --python /app/scripts/blender_asset.py -- \
    run --script /work/apps/<game>/gen_prop.py --output /work/apps/<game>/assets/prop.glb --preview /work/output/prop_preview.png
  ```
- `blender_asset.py` automatically centers the bottom pivot, applies scale, decimates to `--max-tris`, compresses with **`gltfpack -cc`**, and renders a 512×512 PNG preview.
- **Note:** Do not use procedural `bpy` scripts to sculpt realistic humans/creatures—download free CC0/CC-BY-4.0 characters instead and clean/decimate them with `optimize`.

## 3. Fake-3D Pixel Art (`sprite_stack.py`, inspired by `danielwh2/sprite-stacking`)
Turn stacked 2D slice PNG layers into crisp 16-direction rotatable fake-3D sprite sheets using zero GPU inside `toolkit`:
```bash
docker compose run --rm toolkit python /app/scripts/sprite_stack.py \
  --layers-dir /work/apps/<game>/slices --out-dir /work/apps/<game>/assets/sprites --name player_car --directions 16
```
(Pass `--demo` instead of `--layers-dir` to test with a built-in 12-layer retro rally car.)
