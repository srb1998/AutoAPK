#!/usr/bin/env python3
"""
Zero-dependency 16 KB page-size alignment checker for Android .apk and .aab files.
Checks all 64-bit native libraries (arm64-v8a, x86_64) for ELF64 PT_LOAD segment
alignment >= 16384 bytes (0x4000), required by Google Play for Android 15+ devices.
Pure Java/Kotlin apps with no .so files are automatically compliant.
"""

import json
import struct
import sys
import zipfile
from pathlib import Path

PAGE_SIZE_16K = 16384
ELF_MAGIC = b"\x7fELF"
ELFCLASS64 = 2
PT_LOAD = 1
TARGET_64BIT_ABIS = ("arm64-v8a", "x86_64")


def check_elf64_alignment(data: bytes) -> tuple[bool, list[int], str]:
    if len(data) < 64 or data[:4] != ELF_MAGIC:
        return False, [], "Not a valid ELF binary"
    if data[4] != ELFCLASS64:
        return True, [], "32-bit ELF (not subject to 64-bit 16 KB rule)"

    endian = "<" if data[5] == 1 else ">"
    e_phoff = struct.unpack_from(f"{endian}Q", data, 32)[0]
    e_phentsize = struct.unpack_from(f"{endian}H", data, 54)[0]
    e_phnum = struct.unpack_from(f"{endian}H", data, 56)[0]

    alignments: list[int] = []
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        if off + 56 > len(data):
            break
        p_type = struct.unpack_from(f"{endian}I", data, off)[0]
        if p_type == PT_LOAD:
            p_align = struct.unpack_from(f"{endian}Q", data, off + 48)[0]
            alignments.append(p_align)

    if not alignments:
        return False, [], "No PT_LOAD segments found"

    ok = all(a >= PAGE_SIZE_16K and (a % PAGE_SIZE_16K == 0) for a in alignments)
    return ok, alignments, "ok" if ok else f"PT_LOAD p_align < 16384: {alignments}"


def check_archive(archive_path: Path) -> dict:
    if not archive_path.is_file():
        return {"file": str(archive_path), "passed": False, "error": "File not found"}

    checked_libs = []
    failed_libs = []
    all_so_count = 0

    with zipfile.ZipFile(archive_path, "r") as zf:
        for info in zf.infolist():
            name = info.filename
            if not name.endswith(".so"):
                continue
            all_so_count += 1
            if not any(f"/{abi}/" in f"/{name}" for abi in TARGET_64BIT_ABIS):
                continue

            data = zf.read(name)
            ok, aligns, detail = check_elf64_alignment(data)
            entry = {
                "library": name,
                "elf_16kb_aligned": ok,
                "pt_load_alignments": aligns,
                "detail": detail,
            }
            checked_libs.append(entry)
            if not ok:
                failed_libs.append(entry)

    if all_so_count == 0:
        status = "compliant_no_native_libs"
    elif not failed_libs:
        status = "compliant_16kb"
    else:
        status = "non_compliant_16kb"

    return {
        "file": str(archive_path),
        "status": status,
        "passed": len(failed_libs) == 0,
        "total_native_libs": all_so_count,
        "checked_64bit_libs": len(checked_libs),
        "failed_libs": failed_libs,
    }


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: check_16kb.py <path_to_apk_or_aab>", file=sys.stderr)
        return 1
    report = check_archive(Path(sys.argv[1]))
    print(json.dumps(report, indent=2))
    return 0 if report.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
