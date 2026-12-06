#!/usr/bin/env python3
"""
Universal, agent-agnostic MCP configurator for AutoAPK.
Generates ready-to-use MCP configurations for ALL major AI coding agents:
  - .mcp.json      (Standard MCP JSON: Claude Code, Cursor, Windsurf, OpenCode, Cline, etc.)
  - dsh.patch.yml  (DeepSeek Harness `dsh` patch file)

Both files are gitignored so machine-specific absolute paths stay local.
"""

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def build_configs() -> dict:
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

    dsh_patch_path = REPO_ROOT / "dsh.patch.yml"
    dsh_patch_path.write_text("\n".join(dsh_lines) + "\n", encoding="utf-8")

    return {
        "status": "ok",
        "servers_configured": list(mcp_servers.keys()),
        "standard_mcp_json": str(mcp_json_path),
        "dsh_patch_yml": str(dsh_patch_path),
        "agent_hints": {
            "claude_code_cursor_opencode_windsurf": f"Auto-reads {mcp_json_path} (reload/restart agent session to activate MCP tools).",
            "deepseek_harness": f'dsh web --patch "{dsh_patch_path}"',
        },
    }


def main() -> int:
    result = build_configs()
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
