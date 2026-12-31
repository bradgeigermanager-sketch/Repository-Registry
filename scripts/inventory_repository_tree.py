#!/usr/bin/env python3
"""Create a revision-pinned repository file manifest using the GitHub Git Trees API.

If a recursive tree is truncated, enumerate its subtrees individually. Never
mark a manifest complete while a subtree request or reconciliation has failed.
"""
from __future__ import annotations
import argparse, json, os, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

API = "https://api.github.com"

class GitHub:
    def __init__(self, token: str, api: str = API):
        self.api = api.rstrip("/")
        self.token = token
    def get(self, path: str) -> Any:
        req = urllib.request.Request(self.api + path, headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self.token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "repository-registry-tree-inventory/1.0",
        })
        with urllib.request.urlopen(req, timeout=45) as response:
            return json.loads(response.read().decode("utf-8"))

def resolve_commit(client: GitHub, owner: str, repo: str, ref: str) -> tuple[str, str, str]:
    q = urllib.parse.quote(ref, safe="")
    data = client.get(f"/repos/{owner}/{repo}/commits/{q}")
    metadata = client.get(f"/repos/{owner}/{repo}")
    return data["sha"], data["commit"]["tree"]["sha"], str(metadata["id"])

def tree_entries(client: GitHub, owner: str, repo: str, tree_sha: str) -> list[dict[str, Any]]:
    """Fetch a subtree without recursive expansion."""
    q = urllib.parse.quote(tree_sha, safe="")
    data = client.get(f"/repos/{owner}/{repo}/git/trees/{q}")
    if data.get("truncated"):
        raise RuntimeError(f"Non-recursive tree unexpectedly truncated: {tree_sha}")
    return data.get("tree", [])

def enumerate_tree(client: GitHub, owner: str, repo: str, root_tree_sha: str) -> tuple[list[dict[str, Any]], list[str]]:
    q = urllib.parse.quote(root_tree_sha, safe="")
    data = client.get(f"/repos/{owner}/{repo}/git/trees/{q}?recursive=1")
    if not data.get("truncated"):
        return data.get("tree", []), []
    # Fallback: traverse each subtree individually, retaining root-relative paths.
    errors: list[str] = []
    collected: list[dict[str, Any]] = []
    stack: list[tuple[str, str]] = [("", root_tree_sha)]
    while stack:
        prefix, sha = stack.pop()
        try:
            for item in tree_entries(client, owner, repo, sha):
                path = f"{prefix}/{item['path']}" if prefix else item["path"]
                entry = dict(item)
                entry["path"] = path
                collected.append(entry)
                if item.get("type") == "tree":
                    stack.append((path, item["sha"]))
        except Exception as exc:
            errors.append(f"{prefix or '.'}: {type(exc).__name__}: {exc}")
    return collected, errors

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--owner", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--ref", default="main")
    p.add_argument("--output", required=True)
    p.add_argument("--api-url", default=API)
    args = p.parse_args()
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("GH_TOKEN or GITHUB_TOKEN is required for reliable private-repository access.", file=sys.stderr)
        return 2
    client = GitHub(token, args.api_url)
    observed = datetime.now(timezone.utc).isoformat()
    try:
        commit, root_tree, repository_id = resolve_commit(client, args.owner, args.repo, args.ref)
        entries, errors = enumerate_tree(client, args.owner, args.repo, root_tree)
    except Exception as exc:
        print(f"inventory failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    entries.sort(key=lambda x: x.get("path", ""))
    paths = [x.get("path", "") for x in entries]
    if len(paths) != len(set(paths)):
        errors.append("duplicate paths detected")
    normalized = []
    for item in entries:
        normalized.append({
            "path": item.get("path", ""),
            "type": item.get("type", "unknown"),
            "mode": item.get("mode", ""),
            "sha": item.get("sha", ""),
            **({"size_bytes": item["size"]} if isinstance(item.get("size"), int) else {}),
            "extension": Path(item.get("path", "")).suffix.lower() or None,
            "format_classification": "unclassified",
            "format_confidence": "unknown",
            "role": "unclassified",
            "role_confidence": "unknown",
        })
    files = sum(x["type"] == "blob" for x in normalized)
    dirs = sum(x["type"] == "tree" for x in normalized)
    symlinks = sum(x["mode"] == "120000" for x in normalized)
    submodules = sum(x["mode"] == "160000" or x["type"] == "commit" for x in normalized)
    manifest = {
        "schema_version": "1.0.0",
        "repository_id": f"github:{repository_id}",
        "repository_full_name": f"{args.owner}/{args.repo}",
        "source_ref": args.ref,
        "source_commit_sha": commit,
        "observed_at": observed,
        "tree_completeness": "partial" if errors else "complete",
        "tree_truncated": bool(errors),
        "enumeration_method": "GitHub Git Trees API recursive; subtree fallback when truncated",
        "entry_count": len(normalized),
        "file_count": files,
        "directory_count": dirs,
        "symlink_count": symlinks,
        "submodule_count": submodules,
        "validation_status": "partial" if errors else "not_run",
        "limitations": errors,
        "entries": normalized,
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise FileExistsError(f"Refusing to overwrite existing manifest: {out}")
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"manifest={out} commit={commit} entries={len(normalized)} completeness={manifest['tree_completeness']}")
    return 0 if not errors else 2

if __name__ == "__main__":
    raise SystemExit(main())
