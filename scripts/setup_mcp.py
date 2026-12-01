#!/usr/bin/env python3
"""
Universal, agent-agnostic MCP configurator for AutoAPK.
Detects AutoAPK and (if installed) local OpenGame Studio, then generates ready-to-use
MCP configurations for ALL major AI coding agents:
  - .mcp.json      (Standard MCP JSON: Claude Code, Cursor, Windsurf, OpenCode, Cline, etc.)
  - dsh.patch.yml  (DeepSeek Harness `dsh` patch file)

Both files are gitignored so machine-specific absolute paths stay local.
"""

import argparse
import json
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def find_opengame_dir() -> Path | None:
    candidates: list[Path] = []
    env_dir = os.environ.get("OPENGAME_DIR")
    if env_dir:
        candidates.append(Path(env_dir))
    candidates.extend([
        REPO_ROOT / "opengame",
        REPO_ROOT.parent / "opengame",
        Path.home() / "opengame",
    ])
    for cand in candidates:
        if (cand / "package.json").is_file() and (cand / "templates").is_dir():
            return cand.resolve()
    return None


def detect_opengame_mcp_entry(opengame_dir: Path) -> tuple[str, list[str], str]:
    """
    Inspect OpenGame's package.json and built files to determine the exact stdio MCP command.
    Returns (command, args, cwd).
    """
    pkg_path = opengame_dir / "package.json"
    try:
        pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    except Exception:
        pkg = {}

    scripts = pkg.get("scripts", {}) if isinstance(pkg.get("scripts"), dict) else {}
    bin_field = pkg.get("bin")

    # 1. Check built MCP entrypoints commonly used by OpenGame
    for rel in (
        "dist/mcp/index.js",
        "dist/mcp.js",
        "packages/mcp/dist/index.js",
        "mcp/dist/index.js",
        "studio/dist/mcp.js",
    ):
        candidate = opengame_dir / rel
        if candidate.is_file():
            return ("node", [candidate.as_posix()], opengame_dir.as_posix())

    # 2. Check package.json bin entry mentioning mcp
    if isinstance(bin_field, dict):
        for name, target in bin_field.items():
            if "mcp" in name.lower():
                return ("node", [(opengame_dir / target).as_posix()], opengame_dir.as_posix())

    # 3. Check package.json scripts mentioning mcp
    for script_name in ("mcp", "mcp:start", "start:mcp", "studio:mcp"):
        if script_name in scripts:
            return ("npm", ["--prefix", opengame_dir.as_posix(), "run", "--silent", script_name], opengame_dir.as_posix())

    # 4. Safe fallback
    return ("npm", ["--prefix", opengame_dir.as_posix(), "run", "--silent", "mcp"], opengame_dir.as_posix())


def build_configs(include_opengame: bool = True) -> dict:
    compose_posix = (REPO_ROOT / "docker-compose.yml").as_posix()
    autoapk_args = [
        "compose",
        "-f",
        compose_posix,
        "run",
        "-i",
        "--rm",
        "toolkit",
        "python",
        "/app/mcp/server.py",
    ]

    mcp_servers: dict[str, dict] = {
        "autoapk": {
            "command": "docker",
            "args": autoapk_args,
        }
    }

    opengame_dir = find_opengame_dir() if include_opengame else None
    opengame_entry = None
    if opengame_dir is not None:
        og_cmd, og_args, og_cwd = detect_opengame_mcp_entry(opengame_dir)
        mcp_servers["opengame"] = {
            "command": og_cmd,
            "args": og_args,
            "cwd": og_cwd,
        }
        opengame_entry = {"path": og_cwd, "command": og_cmd, "args": og_args}

    # 1. Write standard .mcp.json (Claude Code, Cursor, Windsurf, OpenCode, Cline, etc.)
    mcp_json_path = REPO_ROOT / ".mcp.json"
    mcp_json_path.write_text(
        json.dumps({"mcpServers": mcp_servers}, indent=2) + "\n",
        encoding="utf-8",
    )

    # 2. Write dsh.patch.yml (DeepSeek Harness)
    dsh_lines = [
        "- id: mcp-autoapk",
        "  name: '@deepseek-ai/dsh-mcp-client'",
        "  config:",
        "    serverName: autoapk",
        "    transport: stdio",
        "    command: docker",
        "    args:",
    ]
    for arg in autoapk_args:
        dsh_lines.append(f"      - {arg}")
    dsh_lines.append("    toolCallTimeoutMs: 300000")

    if opengame_entry is not None:
        dsh_lines.extend([
            "",
            "- id: mcp-opengame",
            "  name: '@deepseek-ai/dsh-mcp-client'",
            "  config:",
            "    serverName: opengame",
            "    transport: stdio",
            f"    command: {opengame_entry['command']}",
            "    args:",
        ])
        for arg in opengame_entry["args"]:
            dsh_lines.append(f"      - {arg}")
        dsh_lines.extend([
            f"    cwd: {opengame_entry['path']}",
            "    toolCallTimeoutMs: 300000",
        ])

    dsh_patch_path = REPO_ROOT / "dsh.patch.yml"
    dsh_patch_path.write_text("\n".join(dsh_lines) + "\n", encoding="utf-8")

    return {
        "status": "ok",
        "servers_configured": list(mcp_servers.keys()),
        "standard_mcp_json": str(mcp_json_path),
        "dsh_patch_yml": str(dsh_patch_path),
        "opengame_detected": opengame_entry is not None,
        "opengame": opengame_entry,
        "agent_hints": {
            "claude_code_cursor_opencode_windsurf": f"Auto-reads {mcp_json_path} (reload/restart agent session to activate MCP tools).",
            "deepseek_harness": f'dsh web --patch "{dsh_patch_path}"',
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate universal MCP configs (.mcp.json + dsh.patch.yml) for AutoAPK and OpenGame Studio."
    )
    parser.add_argument(
        "--no-opengame",
        action="store_true",
        help="Configure only AutoAPK MCP even if local OpenGame Studio is present",
    )
    args = parser.parse_args()
    result = build_configs(include_opengame=not args.no_opengame)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
