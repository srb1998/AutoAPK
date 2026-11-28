#!/usr/bin/env python3
"""
Auto-generates a ready-to-use DeepSeek Harness (dsh) MCP patch file (dsh.patch.yml)
using the exact absolute path to this AutoAPK checkout on Windows, macOS, or Linux.
"""

from pathlib import Path


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    compose_posix = (repo_root / "docker-compose.yml").as_posix()
    patch_file = repo_root / "dsh.patch.yml"

    content = f"""- id: mcp-autoapk
  name: '@deepseek-ai/dsh-mcp-client'
  config:
    serverName: autoapk
    transport: stdio
    command: docker
    args:
      - compose
      - -f
      - {compose_posix}
      - run
      - -i
      - --rm
      - toolkit
      - python
      - /app/mcp/server.py
    toolCallTimeoutMs: 300000
"""
    patch_file.write_text(content, encoding="utf-8")
    print(f"Created: {patch_file}")
    print("Launch DeepSeek Harness with MCP enabled:")
    print(f'  dsh web --patch "{patch_file}"')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
