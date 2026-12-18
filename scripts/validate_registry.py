#!/usr/bin/env python3
"""Validate registry data and cross-record references."""
from __future__ import annotations
import json
import sys
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]

def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))

def validate_schema(data, schema_path: Path, label: str):
    schema = load(schema_path)
    errors = sorted(Draft202012Validator(schema).iter_errors(data), key=lambda e: list(map(str, e.path)))
    if errors:
        for error in errors:
            print(f"{label}: {'/'.join(map(str, error.path))}: {error.message}")
        return False
    return True

def main() -> int:
    registry = load(ROOT / "registry/registry.json")
    snapshot = load(ROOT / "registry/inventory/snapshots/2026-12-18-initial.json")
    artifact_index = load(ROOT / "registry/artifacts/research-papers-index.json")
    ok = True
    ok &= validate_schema(registry, ROOT / "schemas/registry.schema.json", "registry")
    ok &= validate_schema(snapshot, ROOT / "schemas/inventory-snapshot.schema.json", "snapshot")
    ok &= validate_schema(artifact_index, ROOT / "schemas/artifact-index.schema.json", "artifact-index")

    repositories = registry["repositories"]
    ids = [r["repository_id"] for r in repositories]
    names = [r["full_name"].casefold() for r in repositories]
    if len(ids) != len(set(ids)):
        print("registry: duplicate repository_id"); ok = False
    if len(names) != len(set(names)):
        print("registry: duplicate full_name"); ok = False

    repo_ids = set(ids)
    for relationship in registry["relationships"]:
        for key in ("from_repository_id", "to_repository_id"):
            if relationship[key] not in repo_ids:
                print(f"relationship {relationship['relationship_id']}: unknown {key}"); ok = False
    for artifact in registry["artifacts"]:
        if artifact["repository_id"] not in repo_ids:
            print(f"artifact {artifact['artifact_id']}: unknown repository"); ok = False

    print(f"repositories={len(repositories)} artifacts_indexed={len(artifact_index['artifacts'])}")
    print(f"inventory_completeness={snapshot['completeness']}")
    print("validation=PASS" if ok else "validation=FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
