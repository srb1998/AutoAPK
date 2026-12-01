#!/usr/bin/env python3
"""
Automated, agent-agnostic Full OpenGame Studio installer for AutoAPK.
Run by any AI coding agent (or manually) to:
  1. Verify Node.js >= 22.18.0 (and report exact upgrade command if missing/older)
  2. Clone (or update) https://github.com/nexu-io/opengame.git next to AutoAPK (../opengame)
  3. Install dependencies (`npm ci`) and build the Studio (`npm run build:studio`)
  4. Automatically wire OpenGame + AutoAPK into universal MCP configs via scripts/setup_mcp.py
"""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OPENGAME_REPO_URL = "https://github.com/nexu-io/opengame.git"
MIN_NODE = (22, 18, 0)


def run_cmd(cmd: list[str], cwd: Path | None = None, timeout: int = 600) -> tuple[bool, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode == 0, proc.stdout.strip(), proc.stderr.strip()
    except FileNotFoundError:
        return False, "", f"Command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return False, "", f"Timed out after {timeout}s"


def parse_node_version(ver_str: str) -> tuple[int, int, int] | None:
    m = re.search(r"v?(\d+)\.(\d+)\.(\d+)", ver_str)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def node_upgrade_hint() -> str:
    sys_name = platform.system().lower()
    if sys_name == "windows":
        return "winget install --id OpenJS.NodeJS.LTS -e (or download Node.js 22 LTS from https://nodejs.org/)"
    if sys_name == "darwin":
        return "brew install node@22 (or download Node.js 22 LTS from https://nodejs.org/)"
    return "Install Node.js 22.18+ via nvm (`nvm install 22 && nvm use 22`) or https://nodejs.org/"


def main() -> int:
    parser = argparse.ArgumentParser(description="Automate Full OpenGame Studio setup and MCP wiring for AutoAPK.")
    parser.add_argument(
        "--dir",
        type=Path,
        default=Path(os.environ.get("OPENGAME_DIR", str(REPO_ROOT.parent / "opengame"))),
        help="Target directory for OpenGame Studio (default: ../opengame)",
    )
    parser.add_argument("--check-only", action="store_true", help="Only check prerequisites without cloning/building")
    args = parser.parse_args()

    target_dir = args.dir.resolve()
    npm_bin = "npm.cmd" if platform.system().lower() == "windows" and shutil.which("npm.cmd") else "npm"

    # 1. Check Node.js >= 22.18.0
    ok_node, node_out, node_err = run_cmd(["node", "--version"], timeout=15)
    parsed = parse_node_version(node_out) if ok_node else None
    node_ready = parsed is not None and parsed >= MIN_NODE

    if not node_ready:
        print(json.dumps({
            "status": "needs_node",
            "node_detected": node_out or None,
            "required_min": "v22.18.0",
            "install_hint": node_upgrade_hint(),
            "next_action": "Install or upgrade Node.js to v22.18.0+, open a fresh shell, then re-run python scripts/setup_opengame.py.",
        }, indent=2))
        return 2

    if shutil.which("git") is None:
        print(json.dumps({"status": "error", "error": "git is not installed in PATH."}), file=sys.stderr)
        return 1

    if args.check_only:
        print(json.dumps({
            "status": "ready_to_install",
            "node_version": node_out,
            "target_dir": str(target_dir),
            "already_cloned": (target_dir / "package.json").is_file(),
        }, indent=2))
        return 0

    # 2. Clone or update OpenGame
    if not (target_dir / ".git").is_dir():
        target_dir.parent.mkdir(parents=True, exist_ok=True)
        ok, out, err = run_cmd(["git", "clone", "--depth", "1", OPENGAME_REPO_URL, str(target_dir)], timeout=300)
        if not ok:
            print(json.dumps({"status": "error", "stage": "git_clone", "stderr": err[-1200:]}), file=sys.stderr)
            return 1
    else:
        run_cmd(["git", "pull", "--ff-only"], cwd=target_dir, timeout=180)

    # 3. Install dependencies & build Studio
    ok, out, err = run_cmd([npm_bin, "ci"], cwd=target_dir, timeout=600)
    if not ok:
        print(json.dumps({"status": "error", "stage": "npm_ci", "stderr": err[-1500:]}), file=sys.stderr)
        return 1

    ok, out, err = run_cmd([npm_bin, "run", "build:studio"], cwd=target_dir, timeout=600)
    if not ok:
        print(json.dumps({"status": "error", "stage": "build_studio", "stderr": err[-1500:]}), file=sys.stderr)
        return 1

    # 4. Wire universal MCP configs (.mcp.json + dsh.patch.yml)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import setup_mcp  # noqa: E402
    os.environ["OPENGAME_DIR"] = str(target_dir)
    mcp_result = setup_mcp.build_configs(include_opengame=True)

    print(json.dumps({
        "status": "ready",
        "opengame_dir": str(target_dir),
        "node_version": node_out,
        "start_studio_cmd": f'cd "{target_dir}" && npm start',
        "mcp": mcp_result,
        "next_action": "Reload/restart your coding agent session so it loads the updated MCP config (.mcp.json or dsh.patch.yml).",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
