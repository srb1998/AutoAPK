#!/usr/bin/env python3
"""
Headless Blender helper for AutoAPK (`blender-studio` container).
Run inside Blender:
  blender -b --python /app/scripts/blender_asset.py -- optimize --input in.glb --output out.glb --max-tris 5000 --preview preview.png
  blender -b --python /app/scripts/blender_asset.py -- run --script gen.py --output out.glb --preview preview.png
"""

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import bpy  # type: ignore
from mathutils import Vector  # type: ignore


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mesh_objects():
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def total_triangles() -> int:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    tris = 0
    for obj in mesh_objects():
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        tris += len(mesh.loop_triangles)
        ev.to_mesh_clear()
    return tris


def normalize_bounds_and_pivot(target_height: float | None = None) -> dict:
    objs = mesh_objects()
    if not objs:
        return {"meshes": 0, "triangles": 0}

    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    min_v = Vector((math.inf, math.inf, math.inf))
    max_v = Vector((-math.inf, -math.inf, -math.inf))
    for o in objs:
        for corner in o.bound_box:
            wc = o.matrix_world @ Vector(corner)
            min_v.x, min_v.y, min_v.z = min(min_v.x, wc.x), min(min_v.y, wc.y), min(min_v.z, wc.z)
            max_v.x, max_v.y, max_v.z = max(max_v.x, wc.x), max(max_v.y, wc.y), max(max_v.z, wc.z)

    center_x = (min_v.x + max_v.x) * 0.5
    center_y = (min_v.y + max_v.y) * 0.5
    bottom_z = min_v.z
    height = max(1e-5, max_v.z - min_v.z)
    scale_factor = (target_height / height) if target_height and target_height > 0 else 1.0

    for o in objs:
        o.location.x = (o.location.x - center_x) * scale_factor
        o.location.y = (o.location.y - center_y) * scale_factor
        o.location.z = (o.location.z - bottom_z) * scale_factor
        o.scale *= scale_factor
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    return {
        "meshes": len(objs),
        "triangles": total_triangles(),
        "dimensions_m": [
            round((max_v.x - min_v.x) * scale_factor, 4),
            round((max_v.y - min_v.y) * scale_factor, 4),
            round(height * scale_factor, 4),
        ],
    }


def decimate_if_needed(max_tris: int) -> int:
    if max_tris <= 0:
        return total_triangles()
    cur = total_triangles()
    if cur <= max_tris:
        return cur
    ratio = max(0.05, min(1.0, max_tris / float(cur)))
    for obj in mesh_objects():
        mod = obj.modifiers.new(name="AutoAPKDecimate", type="DECIMATE")
        mod.ratio = ratio
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return total_triangles()


def render_cpu_preview(preview_path: Path) -> None:
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(preview_path)

    # Compute scene bounds for framing
    objs = mesh_objects()
    min_v = Vector((math.inf, math.inf, math.inf))
    max_v = Vector((-math.inf, -math.inf, -math.inf))
    for o in objs:
        for corner in o.bound_box:
            wc = o.matrix_world @ Vector(corner)
            min_v.x, min_v.y, min_v.z = min(min_v.x, wc.x), min(min_v.y, wc.y), min(min_v.z, wc.z)
            max_v.x, max_v.y, max_v.z = max(max_v.x, wc.x), max(max_v.y, wc.y), max(max_v.z, wc.z)
    center = (min_v + max_v) * 0.5
    radius = max(0.5, (max_v - min_v).length * 0.5)

    # Camera
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = center + Vector((radius * 2.2, -radius * 2.2, radius * 1.4))
    direction = center - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj

    # Key light
    light_data = bpy.data.lights.new("KeyLight", type="SUN")
    light_data.energy = 3.0
    light_obj = bpy.data.objects.new("KeyLight", light_data)
    scene.collection.objects.link(light_obj)
    light_obj.rotation_euler = (math.radians(45), math.radians(15), math.radians(30))

    # Neutral world background
    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.08, 0.1, 0.14, 1.0)
        bg.inputs[1].default_value = 0.8

    bpy.ops.render.render(write_still=True)


def export_glb(output_path: Path, compress_gltfpack: bool = True) -> dict:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path = output_path.with_suffix(".raw.glb") if compress_gltfpack and shutil.which("gltfpack") else output_path
    bpy.ops.export_scene.gltf(
        filepath=str(raw_path),
        export_format="GLB",
        use_selection=False,
        export_apply=True,
    )
    packed = False
    if raw_path != output_path:
        proc = subprocess.run(
            ["gltfpack", "-i", str(raw_path), "-o", str(output_path), "-cc"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and output_path.is_file():
            raw_path.unlink(missing_ok=True)
            packed = True
        else:
            shutil.move(str(raw_path), str(output_path))
    return {
        "output": str(output_path),
        "size_bytes": output_path.stat().st_size,
        "gltfpack_compressed": packed,
    }


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Headless Blender 3D asset optimizer & runner.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_opt = sub.add_parser("optimize", help="Clean pivot/scale, decimate, export GLB, and compress")
    p_opt.add_argument("--input", type=Path, required=True)
    p_opt.add_argument("--output", type=Path, required=True)
    p_opt.add_argument("--max-tris", type=int, default=5000)
    p_opt.add_argument("--target-height", type=float, default=None)
    p_opt.add_argument("--preview", type=Path, default=None)

    p_run = sub.add_parser("run", help="Run a bpy generator script, normalize, export GLB, and compress")
    p_run.add_argument("--script", type=Path, required=True)
    p_run.add_argument("--output", type=Path, required=True)
    p_run.add_argument("--max-tris", type=int, default=5000)
    p_run.add_argument("--preview", type=Path, default=None)

    args = parser.parse_args(argv)
    clear_scene()

    if args.cmd == "optimize":
        ext = args.input.suffix.lower()
        if ext in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=str(args.input))
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(args.input))
        elif ext == ".obj":
            bpy.ops.wm.obj_import(filepath=str(args.input))
        else:
            raise ValueError(f"Unsupported 3D input format: {ext}")
        stats = normalize_bounds_and_pivot(args.target_height)
    else:
        code = args.script.read_text(encoding="utf-8")
        exec(compile(code, str(args.script), "exec"), {"__name__": "__main__", "bpy": bpy})
        stats = normalize_bounds_and_pivot(None)

    stats["triangles_after_decimate"] = decimate_if_needed(args.max_tris)
    export_info = export_glb(args.output, compress_gltfpack=True)

    if args.preview:
        render_cpu_preview(args.preview)
        export_info["preview"] = str(args.preview)

    print(json.dumps({**stats, **export_info}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
