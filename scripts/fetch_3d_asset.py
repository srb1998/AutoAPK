#!/usr/bin/env python3
"""
Zero-dependency free 3D asset searcher & downloader for AutoAPK.
Uses the public Hugging Face `scenario-labs/3d-collection` dataset (CC-BY-4.0 assets)
so agents can fetch real .glb 3D models without paid Meshy/Tripo/Scenario accounts.
Automatically updates ATTRIBUTION.md whenever an asset is downloaded.
"""

import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

DATASET_REPO = "scenario-labs/3d-collection"
TREE_API = f"https://huggingface.co/api/datasets/{DATASET_REPO}/tree/main"
RESOLVE_BASE = f"https://huggingface.co/datasets/{DATASET_REPO}/resolve/main"
USER_AGENT = "AutoAPK/3.0"


def _fetch_json(url: str, timeout: int = 30):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def list_tree(subpath: str = "", recursive: bool = True) -> list[dict]:
    url = TREE_API
    if subpath:
        url = f"{TREE_API}/{urllib.parse.quote(subpath.strip('/'))}"
    if recursive:
        url += "?recursive=true"
    data = _fetch_json(url, timeout=45)
    return data if isinstance(data, list) else []


def search_assets(query: str, ext: str = ".glb", limit: int = 20) -> list[dict]:
    terms = [t.lower() for t in query.split() if t.strip()]
    entries = list_tree(recursive=True)
    matches = []
    for item in entries:
        if item.get("type") != "file":
            continue
        path = item.get("path", "")
        lower = path.lower()
        if ext and not lower.endswith(ext.lower()):
            continue
        if all(t in lower for t in terms):
            matches.append({
                "path": path,
                "size_bytes": item.get("size", 0),
                "url": f"{RESOLVE_BASE}/{urllib.parse.quote(path)}",
                "license": "CC-BY-4.0 (verify dataset metadata; attribution required)",
            })
            if len(matches) >= limit:
                break
    return matches


def download_asset(repo_path: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    clean_path = repo_path.lstrip("/")
    url = f"{RESOLVE_BASE}/{urllib.parse.quote(clean_path)}"
    dest = out_dir / Path(clean_path).name

    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=180) as resp:
        dest.write_bytes(resp.read())

    # Record CC-BY-4.0 attribution automatically
    attr_file = out_dir / "ATTRIBUTION.md"
    header = "# 3D Asset Attributions\n\nAssets sourced from `scenario-labs/3d-collection` (Hugging Face, CC-BY-4.0):\n\n"
    line = f"- `{dest.name}` — Source: `{DATASET_REPO}/{clean_path}` (License: CC-BY-4.0)\n"
    if not attr_file.exists():
        attr_file.write_text(header + line, encoding="utf-8")
    else:
        existing = attr_file.read_text(encoding="utf-8")
        if line not in existing:
            attr_file.write_text(existing + line, encoding="utf-8")

    return dest


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Search and download free CC-BY-4.0 .glb models from scenario-labs/3d-collection."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Search .glb models by keyword")
    p_search.add_argument("query", type=str, help="Keyword(s), e.g. 'car', 'knight', 'tree'")
    p_search.add_argument("--ext", type=str, default=".glb", help="File extension filter (default: .glb)")
    p_search.add_argument("--limit", type=int, default=20, help="Maximum results (default: 20)")

    p_dl = sub.add_parser("download", help="Download a model path from the dataset")
    p_dl.add_argument("repo_path", type=str, help="Exact file path returned by 'search'")
    p_dl.add_argument("--out", type=Path, required=True, help="Output directory")

    args = parser.parse_args()
    try:
        if args.cmd == "search":
            results = search_assets(args.query, ext=args.ext, limit=args.limit)
            print(json.dumps({"dataset": DATASET_REPO, "count": len(results), "results": results}, indent=2))
            return 0
        else:
            dest = download_asset(args.repo_path, args.out)
            print(json.dumps({
                "downloaded": str(dest),
                "size_bytes": dest.stat().st_size,
                "attribution_updated": str(args.out / "ATTRIBUTION.md"),
            }, indent=2))
            return 0
    except Exception as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
