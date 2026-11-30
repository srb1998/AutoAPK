#!/usr/bin/env python3
"""
Zero-dependency CC0 game SFX & 3D asset pack fetcher for AutoAPK.
Downloads curated CC0 (Public Domain) ZIP packs from Kenney.nl (or any direct CC0 ZIP URL),
extracts audio (.ogg/.wav) or 3D (.glb) files cleanly, and logs CC0 attribution.
"""

import argparse
import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

USER_AGENT = "AutoAPK/3.1"

CC0_CATALOG: dict[str, dict[str, str]] = {
    "interface-sounds": {
        "category": "sfx",
        "license": "CC0-1.0 (Public Domain — Kenney.nl)",
        "url": "https://kenney.nl/media/pages/assets/interface-sounds/624a24d47c-1677589695/kenney_interface-sounds.zip",
        "desc": "100 clean UI clicks, hovers, switches, and confirm/error chimes",
    },
    "impact-sounds": {
        "category": "sfx",
        "license": "CC0-1.0 (Public Domain — Kenney.nl)",
        "url": "https://kenney.nl/media/pages/assets/impact-sounds/9b1749c698-1677589677/kenney_impact-sounds.zip",
        "desc": "130+ crisp metal, wood, glass, and crash impact SFX",
    },
    "digital-audio": {
        "category": "sfx",
        "license": "CC0-1.0 (Public Domain — Kenney.nl)",
        "url": "https://kenney.nl/media/pages/assets/digital-audio/55447f8636-1677589620/kenney_digital-audio.zip",
        "desc": "Arcade power-ups, lasers, phasers, and retro game-over SFX",
    },
    "sci-fi-sounds": {
        "category": "sfx",
        "license": "CC0-1.0 (Public Domain — Kenney.nl)",
        "url": "https://kenney.nl/media/pages/assets/sci-fi-sounds/3c41fb3cb5-1677589726/kenney_sci-fi-sounds.zip",
        "desc": "Thrusters, doors, lasers, force fields, and sci-fi engine SFX",
    },
    "car-kit-3d": {
        "category": "3d",
        "license": "CC0-1.0 (Public Domain — Kenney.nl)",
        "url": "https://kenney.nl/media/pages/assets/car-kit/860a0d6931-1725368351/kenney_car-kit.zip",
        "desc": "Low-poly 3D vehicles (sports, sedan, SUV, taxi, police, racer) in GLB/OBJ/FBX",
    },
}


def download_and_extract(
    url: str,
    out_dir: Path,
    exts: tuple[str, ...],
    source_label: str,
    license_label: str,
    limit: int = 0,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=180) as resp:
        raw = resp.read()

    extracted: list[str] = []
    with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
        for member in sorted(zf.namelist()):
            lower = member.lower()
            if member.endswith("/") or "__macosx" in lower:
                continue
            if not any(lower.endswith(e) for e in exts):
                continue
            dest = out_dir / Path(member).name
            dest.write_bytes(zf.read(member))
            extracted.append(dest.name)
            if limit > 0 and len(extracted) >= limit:
                break

    attr_file = out_dir / "ATTRIBUTION.md"
    line = f"- Pack `{source_label}` ({len(extracted)} files) — {license_label} ({url})\n"
    if not attr_file.exists():
        attr_file.write_text("# Asset Attributions\n\n" + line, encoding="utf-8")
    else:
        existing = attr_file.read_text(encoding="utf-8")
        if line not in existing:
            attr_file.write_text(existing + line, encoding="utf-8")

    return {
        "source": source_label,
        "output_dir": str(out_dir),
        "extracted_count": len(extracted),
        "sample_files": extracted[:20],
        "license": license_label,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Download CC0 SFX or 3D asset packs into your AutoAPK project.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List built-in CC0 packs")

    p_get = sub.add_parser("get", help="Download a built-in CC0 pack by name")
    p_get.add_argument("pack", choices=sorted(CC0_CATALOG.keys()), help="Pack ID from 'list'")
    p_get.add_argument("--out", type=Path, required=True, help="Output folder (e.g. /work/apps/<game>/assets/audio)")
    p_get.add_argument("--limit", type=int, default=0, help="Optional max files to extract (0 = all)")

    p_url = sub.add_parser("url", help="Download and extract audio/3D files from any direct CC0 ZIP URL")
    p_url.add_argument("zip_url", type=str, help="Direct HTTPS URL to a .zip archive")
    p_url.add_argument("--out", type=Path, required=True, help="Output folder")
    p_url.add_argument("--ext", type=str, default=".ogg,.wav,.mp3", help="Comma-separated extensions to extract")
    p_url.add_argument("--limit", type=int, default=0, help="Optional max files to extract")

    args = parser.parse_args()
    try:
        if args.cmd == "list":
            print(json.dumps(CC0_CATALOG, indent=2))
            return 0
        if args.cmd == "get":
            meta = CC0_CATALOG[args.pack]
            exts = (".ogg", ".wav", ".mp3") if meta["category"] == "sfx" else (".glb", ".gltf")
            info = download_and_extract(
                meta["url"], args.out, exts, args.pack, meta["license"], limit=args.limit
            )
            print(json.dumps(info, indent=2))
            return 0
        exts = tuple(e.strip().lower() for e in args.ext.split(",") if e.strip())
        info = download_and_extract(
            args.zip_url, args.out, exts, Path(args.zip_url).name, "User-provided CC0/open pack", limit=args.limit
        )
        print(json.dumps(info, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
