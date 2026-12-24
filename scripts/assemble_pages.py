#!/usr/bin/env python3
"""Assemble a static Pages site from allowlisted local files and pinned external files."""
from __future__ import annotations
import hashlib
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "publication-manifest.json"
OUTPUT = ROOT / "_site"
LOCAL_ALLOWLIST = ["index.html", ".nojekyll", "registry", "schemas", "assets", "resources", "operations", "repositories"]


def safe_relative(value: str) -> PurePosixPath:
    p = PurePosixPath(value)
    if p.is_absolute() or not p.parts or any(part in ("", ".", "..") for part in p.parts):
        raise ValueError(f"Unsafe relative path: {value!r}")
    if "\\" in value or "\x00" in value:
        raise ValueError(f"Unsafe path characters: {value!r}")
    return p


def fetch_source(repository: str, commit: str, path: str) -> bytes:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError(f"Invalid repository: {repository}")
    if not re.fullmatch(r"[0-9a-fA-F]{40}", commit):
        raise ValueError(f"Production source ref must be a full commit SHA: {commit}")
    url = f"https://raw.githubusercontent.com/{repository}/{commit}/{path}"
    headers = {"User-Agent": "repository-pages-assembler/1.0"}
    token = os.environ.get("PAGES_SOURCE_READ_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Source fetch failed ({exc.code}): {repository}@{commit}:{path}") from exc


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("publisher", {}).get("production_branch") != "main":
        raise ValueError("Production publisher branch must be main")
    policy = manifest["policy"]
    if policy.get("production_requires_pinned_commit") is not True or policy.get("require_sha256") is not True:
        raise ValueError("Production imports must require pinned commits and SHA-256")
    if policy.get("execute_imported_content") is not False:
        raise ValueError("Imported content execution must remain disabled")

    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir(parents=True)
    for item in LOCAL_ALLOWLIST:
        source = ROOT / item
        if source.is_file():
            shutil.copy2(source, OUTPUT / source.name)
        elif source.is_dir():
            shutil.copytree(source, OUTPUT / source.name, dirs_exist_ok=True)

    ids, destinations = set(), set()
    provenance = []
    for entry in manifest.get("imports", []):
        identifier = entry["id"]
        if identifier in ids:
            raise ValueError(f"Duplicate import ID: {identifier}")
        ids.add(identifier)
        source_path = safe_relative(entry["source_path"])
        destination = safe_relative(entry["destination"])
        if str(destination) in destinations:
            raise ValueError(f"Duplicate destination: {destination}")
        destinations.add(str(destination))
        status = entry["content_status"]
        if status == "experimental-preview":
            raise ValueError("Experimental preview content cannot enter a production Pages build")
        if status not in ("approved", "draft-origin-approved"):
            raise ValueError(f"Unapproved content status: {status}")
        if status == "draft-origin-approved" and not policy.get("allow_draft_origin_only_when_approved"):
            raise ValueError("Draft-origin publication is disabled by policy")
        raw = fetch_source(entry["repository"], entry["source_ref"], str(source_path))
        digest = hashlib.sha256(raw).hexdigest()
        if digest.lower() != entry["sha256"].lower():
            raise ValueError(f"SHA-256 mismatch for import {identifier}")
        target = OUTPUT.joinpath(*destination.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            raise ValueError(f"Import would overwrite local or previously imported content: {destination}")
        target.write_bytes(raw)
        provenance.append({
            "id": identifier, "repository": entry["repository"],
            "source_ref": entry["source_ref"], "source_branch": entry.get("source_branch"),
            "source_path": str(source_path), "destination": str(destination),
            "sha256": digest, "content_status": status, "purpose": entry["purpose"],
            "reviewed_at": entry["reviewed_at"]
        })

    report = {
        "schema_version": "1.0.0",
        "publisher_repository": manifest["publisher"]["repository"],
        "publisher_branch": "main",
        "imports": provenance
    }
    (OUTPUT / "publication-provenance.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Assembled {len(provenance)} pinned imports into {OUTPUT}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Pages assembly failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
