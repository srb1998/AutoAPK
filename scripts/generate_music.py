#!/usr/bin/env python3
"""
Studio AI Music generator wrapper for AutoAPK (`music-studio` container, --profile music).
Wraps MIT-licensed ACE-Step 1.5 to generate commercial-safe, loudness-normalized
game soundtracks (.ogg / .wav) with BPM, duration, and prompt control.
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def normalize_to_target(src_audio: Path, dst_audio: Path, fade_sec: float = 1.5) -> None:
    dst_audio.parent.mkdir(parents=True, exist_ok=True)
    if not shutil.which("ffmpeg"):
        shutil.copy2(src_audio, dst_audio)
        return

    af = f"loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=in:st=0:d={fade_sec}"
    cmd = ["ffmpeg", "-y", "-i", str(src_audio), "-af", af]
    if dst_audio.suffix.lower() == ".ogg":
        cmd.extend(["-c:a", "libvorbis", "-q:a", "6"])
    elif dst_audio.suffix.lower() == ".mp3":
        cmd.extend(["-c:a", "libmp3lame", "-q:a", "2"])
    cmd.append(str(dst_audio))
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not dst_audio.is_file():
        shutil.copy2(src_audio, dst_audio)


def find_acestep_cli() -> list[str] | None:
    for binary in ("acestep", "acestep-cli"):
        if shutil.which(binary):
            return [binary]
    try:
        import acestep  # type: ignore  # noqa: F401
        return [sys.executable, "-m", "acestep.cli"]
    except ImportError:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate studio-grade MIT-licensed instrumental game music via ACE-Step 1.5."
    )
    parser.add_argument("--prompt", type=str, required=True, help="Style/mood tags, e.g. 'dark synthwave night racing instrumental, driving bass, 128 bpm'")
    parser.add_argument("--duration", type=float, default=45.0, help="Track length in seconds (default: 45)")
    parser.add_argument("--bpm", type=int, default=124, help="Target BPM hint (default: 124)")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic seed (default: 42)")
    parser.add_argument("--out", type=Path, required=True, help="Destination audio file (.ogg or .wav)")
    args = parser.parse_args()

    cli = find_acestep_cli()
    if not cli:
        print(json.dumps({
            "error": "ACE-Step 1.5 is not installed in this container.",
            "hint": "Run inside the optional music profile: docker compose --profile music run --rm music-studio python /app/scripts/generate_music.py ...",
        }, indent=2), file=sys.stderr)
        return 1

    tmp_dir = args.out.parent / ".acestep_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    raw_out = tmp_dir / "generated.wav"

    full_prompt = f"{args.prompt}, {args.bpm} bpm, instrumental, seamless game soundtrack, no vocals"
    cmd = cli + [
        "--prompt", full_prompt,
        "--lyrics", "[inst]",
        "--audio_duration", str(args.duration),
        "--seed", str(args.seed),
        "--output_path", str(raw_out),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        print(json.dumps({
            "error": "ACE-Step generation failed",
            "stderr_tail": proc.stderr[-1500:],
            "stdout_tail": proc.stdout[-800:],
        }, indent=2), file=sys.stderr)
        return proc.returncode

    # Locate generated audio file
    candidate = raw_out if raw_out.is_file() else next(
        (p for p in sorted(tmp_dir.rglob("*")) if p.suffix.lower() in (".wav", ".flac", ".ogg", ".mp3")),
        None,
    )
    if not candidate:
        print(json.dumps({"error": "ACE-Step exited 0 but no audio file was found in output folder."}), file=sys.stderr)
        return 1

    normalize_to_target(candidate, args.out)
    shutil.rmtree(tmp_dir, ignore_errors=True)

    print(json.dumps({
        "engine": "ACE-Step-1.5 (MIT)",
        "prompt": full_prompt,
        "duration_sec": args.duration,
        "output": str(args.out),
        "size_bytes": args.out.stat().st_size,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
