#!/usr/bin/env python3
"""
Zero-GPU fake-3D pixel-art sprite stacker for AutoAPK (inspired by danielwh2/sprite-stacking).
Turns stacked 2D voxel/slice PNG layers into a crisp multi-direction rotated sprite sheet
with depth shading, optional outline, and JSON metadata for Godot 4 or HTML5 Canvas games.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def _create_demo_layers() -> list[Image.Image]:
    """Generate a compact 12-layer retro voxel rally car for quick smoke testing."""
    size = 32
    layers: list[Image.Image] = []
    for z in range(12):
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if z in (0, 1, 2):
            # Wheels
            for wx, wy in ((7, 6), (21, 6), (7, 22), (21, 22)):
                d.rectangle([wx, wy, wx + 3, wy + 3], fill=(28, 30, 36, 255))
        if z in (2, 3, 4, 5):
            # Main chassis
            d.rectangle([8, 5, 23, 26], fill=(239, 68, 68, 255))
            if z == 3:
                # Headlights & taillights
                d.rectangle([9, 5, 11, 5], fill=(254, 240, 138, 255))
                d.rectangle([20, 5, 22, 5], fill=(254, 240, 138, 255))
                d.rectangle([9, 26, 11, 26], fill=(248, 113, 113, 255))
                d.rectangle([20, 26, 22, 26], fill=(248, 113, 113, 255))
        if z in (6, 7, 8):
            # Cabin & windshield
            d.rectangle([10, 10, 21, 22], fill=(220, 38, 38, 255))
            d.rectangle([11, 10, 20, 12], fill=(56, 189, 248, 255))
            d.rectangle([11, 20, 20, 21], fill=(56, 189, 248, 255))
        if z in (9, 10):
            # Roof with white racing stripe
            d.rectangle([10, 12, 21, 20], fill=(248, 250, 252, 255))
            d.rectangle([14, 12, 17, 20], fill=(15, 23, 42, 255))
        if z == 11:
            # Spoiler lip
            d.rectangle([9, 24, 22, 26], fill=(15, 23, 42, 255))
        layers.append(img)
    return layers


def load_layers_from_dir(layers_dir: Path) -> list[Image.Image]:
    pngs = sorted(p for p in layers_dir.iterdir() if p.is_file() and p.suffix.lower() == ".png")
    if not pngs:
        raise ValueError(f"No PNG slice layers found in: {layers_dir}")
    return [Image.open(p).convert("RGBA") for p in pngs]


def load_layers_from_strip(strip_path: Path, slice_height: int) -> list[Image.Image]:
    strip = Image.open(strip_path).convert("RGBA")
    w, h = strip.size
    if slice_height <= 0 or h % slice_height != 0:
        raise ValueError(f"Strip height {h} is not divisible by slice_height={slice_height}")
    count = h // slice_height
    # Bottom-to-top slice order
    layers = [strip.crop((0, i * slice_height, w, (i + 1) * slice_height)) for i in range(count)]
    return layers


def _shade_layer(img: Image.Image, factor: float) -> Image.Image:
    arr = np.array(img, dtype=np.float32)
    arr[..., :3] = np.clip(arr[..., :3] * factor, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


def _add_outline(frame: Image.Image, color: tuple[int, int, int, int] = (10, 12, 18, 255)) -> Image.Image:
    arr = np.array(frame)
    alpha = arr[..., 3] > 0
    padded = np.pad(alpha, 1, mode="constant", constant_values=False)
    dilated = (
        padded[:-2, 1:-1]
        | padded[2:, 1:-1]
        | padded[1:-1, :-2]
        | padded[1:-1, 2:]
    )
    outline_mask = dilated & (~alpha)
    out = arr.copy()
    out[outline_mask] = color
    return Image.fromarray(out, mode="RGBA")


def render_stack_frame(
    layers: list[Image.Image],
    angle_deg: float,
    z_step: int = 1,
    scale: int = 2,
    outline: bool = True,
) -> Image.Image:
    base_w, base_h = layers[0].size
    diag = int(np.ceil(np.hypot(base_w, base_h))) + 4
    total_lift = len(layers) * z_step
    canvas_w = diag
    canvas_h = diag + total_lift + 4
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))

    n = max(1, len(layers) - 1)
    for idx, layer in enumerate(layers):
        # Gentle vertical ambient occlusion: darker at base, brighter at top
        shade = 0.72 + 0.28 * (idx / n)
        shaded = _shade_layer(layer, shade)
        rotated = shaded.rotate(angle_deg, resample=Image.NEAREST, expand=True)
        rw, rh = rotated.size
        x = (canvas_w - rw) // 2
        y = (canvas_h - diag) + (diag - rh) // 2 - idx * z_step
        canvas.alpha_composite(rotated, (x, max(0, y)))

    if outline:
        canvas = _add_outline(canvas)
    if scale > 1:
        canvas = canvas.resize((canvas_w * scale, canvas_h * scale), resample=Image.NEAREST)
    return canvas


def build_spritesheet(
    layers: list[Image.Image],
    out_dir: Path,
    name: str = "stacked_sprite",
    directions: int = 16,
    z_step: int = 1,
    scale: int = 2,
    outline: bool = True,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = [
        render_stack_frame(
            layers,
            angle_deg=(360.0 * i / directions),
            z_step=z_step,
            scale=scale,
            outline=outline,
        )
        for i in range(directions)
    ]
    fw, fh = frames[0].size
    sheet = Image.new("RGBA", (fw * directions, fh), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.paste(frame, (i * fw, 0))

    sheet_path = out_dir / f"{name}.png"
    meta_path = out_dir / f"{name}.json"
    sheet.save(sheet_path)

    meta = {
        "name": name,
        "spritesheet": sheet_path.name,
        "directions": directions,
        "layers_count": len(layers),
        "frame_width": fw,
        "frame_height": fh,
        "sheet_width": fw * directions,
        "sheet_height": fh,
        "scale": scale,
        "z_step": z_step,
    }
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def main() -> int:
    parser = argparse.ArgumentParser(description="Render rotated fake-3D pixel sprite sheets from stacked PNG layers.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--layers-dir", type=Path, help="Folder of bottom-to-top slice PNGs")
    group.add_argument("--strip", type=Path, help="Vertical slice strip PNG")
    group.add_argument("--demo", action="store_true", help="Generate a demo 12-layer voxel rally car")
    parser.add_argument("--slice-height", type=int, default=32, help="Slice height in px (used with --strip)")
    parser.add_argument("--out-dir", type=Path, required=True, help="Destination directory for spritesheet + JSON")
    parser.add_argument("--name", type=str, default="stacked_sprite", help="Output base filename")
    parser.add_argument("--directions", type=int, default=16, help="Number of rotation angles (default: 16)")
    parser.add_argument("--z-step", type=int, default=1, help="Vertical pixel lift per slice (default: 1)")
    parser.add_argument("--scale", type=int, default=2, help="Nearest-neighbor upscale factor (default: 2)")
    parser.add_argument("--no-outline", action="store_true", help="Disable pixel silhouette outline")
    args = parser.parse_args()

    if args.demo:
        layers = _create_demo_layers()
    elif args.layers_dir:
        layers = load_layers_from_dir(args.layers_dir)
    else:
        layers = load_layers_from_strip(args.strip, args.slice_height)

    meta = build_spritesheet(
        layers=layers,
        out_dir=args.out_dir,
        name=args.name,
        directions=args.directions,
        z_step=args.z_step,
        scale=args.scale,
        outline=not args.no_outline,
    )
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
