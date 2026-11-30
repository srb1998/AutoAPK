#!/usr/bin/env python3
"""
Zero-GPU original game music composer for AutoAPK Audio Studio.
Writes a multi-track Standard MIDI File (Format 1) from either a custom JSON score
or a built-in preset (synthwave, arcade, ambient), renders it through FluidSynth
using FluidR3_GM.sf2, and encodes a loudness-normalized looping .ogg (or .wav) via ffmpeg.
"""

import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

DEFAULT_SOUNDFONT = os.environ.get("SOUNDFONT_PATH", "/usr/share/sounds/sf2/FluidR3_GM.sf2")
TICKS_PER_BEAT = 480


def _vlq(value: int) -> bytes:
    """Encode a non-negative integer as a MIDI variable-length quantity."""
    value = max(0, int(value))
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(out))


def _build_track_chunk(events: list[tuple[int, bytes]]) -> bytes:
    events.sort(key=lambda item: item[0])
    body = bytearray()
    last_tick = 0
    for tick, msg in events:
        delta = max(0, tick - last_tick)
        body.extend(_vlq(delta))
        body.extend(msg)
        last_tick = tick
    # End of track meta-event
    body.extend(b"\x00\xff\x2f\x00")
    return b"MTrk" + struct.pack(">I", len(body)) + bytes(body)


def write_midi_file(score: dict[str, Any], midi_path: Path) -> None:
    bpm = float(score.get("bpm", 120))
    tempo_us = int(round(60_000_000 / max(30.0, min(300.0, bpm))))
    tracks_spec = score.get("tracks", [])

    # Track 0: tempo & time signature meta track
    meta_events: list[tuple[int, bytes]] = [
        (0, b"\xff\x51\x03" + tempo_us.to_bytes(3, "big")),
        (0, b"\xff\x58\x04\x04\x02\x18\x08"),
    ]
    chunks = [_build_track_chunk(meta_events)]

    for idx, tr in enumerate(tracks_spec):
        channel = int(tr.get("channel", idx % 16)) & 0x0F
        program = int(tr.get("program", 0)) & 0x7F
        volume = int(tr.get("volume", 100)) & 0x7F
        events: list[tuple[int, bytes]] = []
        if channel != 9:
            events.append((0, bytes([0xC0 | channel, program])))
        events.append((0, bytes([0xB0 | channel, 7, volume])))

        for note in tr.get("notes", []):
            pitch = int(note["pitch"]) & 0x7F
            start_tick = int(round(float(note["start"]) * TICKS_PER_BEAT))
            dur_tick = max(10, int(round(float(note["dur"]) * TICKS_PER_BEAT)))
            vel = int(note.get("vel", 96)) & 0x7F
            events.append((start_tick, bytes([0x90 | channel, pitch, vel])))
            events.append((start_tick + dur_tick, bytes([0x80 | channel, pitch, 0])))

        chunks.append(_build_track_chunk(events))

    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), TICKS_PER_BEAT)
    midi_path.parent.mkdir(parents=True, exist_ok=True)
    midi_path.write_bytes(header + b"".join(chunks))


def make_preset_score(preset: str, bars: int = 8) -> dict[str, Any]:
    preset = preset.lower()
    total_beats = bars * 4

    if preset == "synthwave":
        # 124 BPM dark synthwave loop (Am - F - C - G)
        roots = [45, 41, 48, 43]  # A2, F2, C3, G2
        chords = [
            [57, 60, 64],  # Am
            [53, 57, 60],  # F
            [60, 64, 67],  # C
            [55, 59, 62],  # G
        ]
        arp_pattern = [0, 1, 2, 1, 2, 1, 0, 2]
        bass_notes, pad_notes, arp_notes, drum_notes = [], [], [], []
        for bar in range(bars):
            r = roots[bar % len(roots)]
            ch = chords[bar % len(chords)]
            b0 = bar * 4.0
            # Driving 8th-note synth bass
            for step in range(8):
                pitch = r if step % 2 == 0 else r + 12
                bass_notes.append({"pitch": pitch, "start": b0 + step * 0.5, "dur": 0.42, "vel": 102})
            # Warm poly pad
            for p in ch:
                pad_notes.append({"pitch": p, "start": b0, "dur": 3.85, "vel": 68})
            # Shimmering arpeggio
            for step, ci in enumerate(arp_pattern):
                arp_notes.append({"pitch": ch[ci] + 12, "start": b0 + step * 0.5, "dur": 0.35, "vel": 78})
            # Punchy 80s drums (ch 9: 36=kick, 38=snare, 42=closed hat)
            for beat in range(4):
                t = b0 + beat
                if beat in (0, 2):
                    drum_notes.append({"pitch": 36, "start": t, "dur": 0.2, "vel": 115})
                if beat in (1, 3):
                    drum_notes.append({"pitch": 38, "start": t, "dur": 0.2, "vel": 105})
                drum_notes.append({"pitch": 42, "start": t, "dur": 0.15, "vel": 72})
                drum_notes.append({"pitch": 42, "start": t + 0.5, "dur": 0.15, "vel": 85})
        return {
            "bpm": 124,
            "bars": bars,
            "tracks": [
                {"name": "SynthBass", "channel": 0, "program": 38, "volume": 105, "notes": bass_notes},
                {"name": "WarmPad", "channel": 1, "program": 89, "volume": 78, "notes": pad_notes},
                {"name": "SawArp", "channel": 2, "program": 81, "volume": 86, "notes": arp_notes},
                {"name": "Drums", "channel": 9, "program": 0, "volume": 105, "notes": drum_notes},
            ],
        }

    if preset == "ambient":
        # 84 BPM atmospheric puzzle/menu loop (Dm9 - BbMaj7 - Gm7 - A7sus4)
        chords = [
            [50, 57, 60, 64],
            [46, 53, 57, 62],
            [43, 50, 53, 58],
            [45, 52, 55, 62],
        ]
        pad_notes, bell_notes = [], []
        for bar in range(bars):
            ch = chords[bar % len(chords)]
            b0 = bar * 4.0
            for p in ch:
                pad_notes.append({"pitch": p, "start": b0, "dur": 3.9, "vel": 64})
            bell_notes.append({"pitch": ch[-1] + 12, "start": b0 + 0.5, "dur": 1.2, "vel": 68})
            bell_notes.append({"pitch": ch[1] + 12, "start": b0 + 2.5, "dur": 1.2, "vel": 58})
        return {
            "bpm": 84,
            "bars": bars,
            "tracks": [
                {"name": "SpacePad", "channel": 0, "program": 91, "volume": 85, "notes": pad_notes},
                {"name": "CrystalBell", "channel": 1, "program": 98, "volume": 75, "notes": bell_notes},
            ],
        }

    # Default: upbeat "arcade" (136 BPM)
    melody = [72, 76, 79, 84, 79, 76, 74, 79, 72, 76, 79, 83, 81, 79, 76, 74]
    bass_roots = [48, 48, 43, 43, 45, 45, 41, 43]
    lead_notes, bass_notes, drum_notes = [], [], []
    for bar in range(bars):
        b0 = bar * 4.0
        r = bass_roots[bar % len(bass_roots)]
        for step in range(4):
            lead_notes.append({
                "pitch": melody[(bar * 4 + step) % len(melody)],
                "start": b0 + step,
                "dur": 0.72,
                "vel": 96,
            })
            bass_notes.append({"pitch": r, "start": b0 + step, "dur": 0.45, "vel": 100})
            drum_notes.append({"pitch": 36 if step % 2 == 0 else 38, "start": b0 + step, "dur": 0.2, "vel": 102})
            drum_notes.append({"pitch": 42, "start": b0 + step + 0.5, "dur": 0.15, "vel": 74})
    return {
        "bpm": 136,
        "bars": bars,
        "tracks": [
            {"name": "SquareLead", "channel": 0, "program": 80, "volume": 96, "notes": lead_notes},
            {"name": "Bass", "channel": 1, "program": 39, "volume": 100, "notes": bass_notes},
            {"name": "Drums", "channel": 9, "program": 0, "volume": 95, "notes": drum_notes},
        ],
    }


def render_audio(
    midi_path: Path,
    output_path: Path,
    soundfont: Path,
    sample_rate: int = 44100,
    gain: float = 0.75,
) -> dict[str, Any]:
    if not shutil.which("fluidsynth"):
        raise RuntimeError("fluidsynth not found in PATH (run inside AutoAPK toolkit container).")
    if not soundfont.is_file():
        raise RuntimeError(f"SoundFont not found: {soundfont}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    raw_wav = output_path.with_suffix(".raw.wav")

    cmd_fs = [
        "fluidsynth",
        "-ni",
        "-g",
        str(gain),
        "-r",
        str(sample_rate),
        "-F",
        str(raw_wav),
        str(soundfont),
        str(midi_path),
    ]
    proc = subprocess.run(cmd_fs, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not raw_wav.is_file():
        raise RuntimeError(f"FluidSynth render failed: {proc.stderr[-800:]}")

    ext = output_path.suffix.lower()
    if shutil.which("ffmpeg"):
        cmd_ff = [
            "ffmpeg",
            "-y",
            "-i",
            str(raw_wav),
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=11",
        ]
        if ext == ".ogg":
            cmd_ff.extend(["-c:a", "libvorbis", "-q:a", "5"])
        elif ext == ".mp3":
            cmd_ff.extend(["-c:a", "libmp3lame", "-q:a", "3"])
        cmd_ff.append(str(output_path))
        ff_proc = subprocess.run(cmd_ff, capture_output=True, text=True, check=False)
        if ff_proc.returncode == 0 and output_path.is_file():
            raw_wav.unlink(missing_ok=True)
        else:
            shutil.move(str(raw_wav), str(output_path))
    else:
        shutil.move(str(raw_wav), str(output_path))

    return {
        "midi": str(midi_path),
        "output": str(output_path),
        "size_bytes": output_path.stat().st_size,
        "soundfont": str(soundfont),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compose & render original MIDI game music via FluidSynth.")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--score", type=Path, help="Path to custom JSON score file")
    src.add_argument("--preset", choices=["synthwave", "arcade", "ambient"], help="Built-in starter music preset")
    parser.add_argument("--bars", type=int, default=8, help="Loop length in bars for --preset (default: 8)")
    parser.add_argument("--out", type=Path, required=True, help="Output audio path (.ogg or .wav)")
    parser.add_argument("--soundfont", type=Path, default=Path(DEFAULT_SOUNDFONT), help="Path to .sf2 SoundFont")
    parser.add_argument("--midi-only", action="store_true", help="Only write the .mid file without rendering")
    parser.add_argument("--keep-midi", action="store_true", help="Keep intermediate .mid alongside output")
    args = parser.parse_args()

    if args.score:
        score = json.loads(args.score.read_text(encoding="utf-8"))
    else:
        score = make_preset_score(args.preset, bars=args.bars)

    midi_path = args.out.with_suffix(".mid")
    write_midi_file(score, midi_path)

    if args.midi_only:
        print(json.dumps({"midi": str(midi_path), "size_bytes": midi_path.stat().st_size}, indent=2))
        return 0

    try:
        info = render_audio(midi_path, args.out, args.soundfont)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1

    if not args.keep_midi:
        midi_path.unlink(missing_ok=True)
        info.pop("midi", None)

    print(json.dumps(info, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
