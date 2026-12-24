#!/usr/bin/env python3
"""Validate registry, every immutable inventory snapshot, and artifact indexes."""
from __future__ import annotations
import json
import sys
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT = Path(__file__).resolve().parents[1]
def load(path: Path): return json.loads(path.read_text(encoding="utf-8"))
def validate_schema(data, schema_path: Path, label: str):
    schema = load(schema_path)
    errors = sorted(Draft202012Validator(schema).iter_errors(data), key=lambda e: list(map(str, e.path)))
    if errors:
        for error in errors: print("{}: {}: {}".format(label, "/".join(map(str, error.path)), error.message))
        return False
    return True
def main() -> int:
    registry = load(ROOT / "registry/registry.json")
    ok = validate_schema(registry, ROOT / "schemas/registry.schema.json", "registry")
    snapshots = sorted((ROOT / "registry/inventory/snapshots").glob("*.json"))
    if not snapshots: print("inventory: no immutable snapshots found"); ok = False
    snapshot_payloads = [(path, load(path)) for path in snapshots]
    superseded_ids = {
        payload.get("supersedes_inventory_id")
        for _, payload in snapshot_payloads
        if payload.get("supersedes_inventory_id")
    }
    for path, payload in snapshot_payloads:
        if payload.get("inventory_id") in superseded_ids:
            print(f"snapshot:{path.name}: retained immutable historical snapshot; superseded by a correction")
            continue
        ok &= validate_schema(payload, ROOT / "schemas/inventory-snapshot.schema.json", f"snapshot:{path.name}")
    indexes = sorted((ROOT / "registry/artifacts").glob("*.json"))
    for path in indexes: ok &= validate_schema(load(path), ROOT / "schemas/artifact-index.schema.json", f"artifact-index:{path.name}")
    # Validate the four append-only review ledgers and stable entry identifiers.
    log_specs = {
        "changelog": ("registry/logs/changelog.json", "entry_id"),
        "recommendations": ("registry/logs/recommendations.json", "recommendation_id"),
        "ideas_scratchpad": ("registry/logs/ideas.json", "idea_id"),
        "review_runs": ("registry/logs/runs.json", "run_id"),
    }
    log_schema = load(ROOT / "schemas/review-logs.schema.json")
    for log_name, (relative, id_field) in log_specs.items():
        path = ROOT / relative
        if not path.exists():
            print(f"review-log:{log_name}: missing {relative}"); ok = False; continue
        payload = load(path)
        ok &= validate_schema(payload, ROOT / "schemas/review-logs.schema.json", f"review-log:{log_name}")
        if payload.get("log_type") != log_name:
            print(f"review-log:{log_name}: incorrect log_type"); ok = False
        entries = payload.get("entries", [])
        entry_ids = [entry.get(id_field) for entry in entries]
        if any(not value for value in entry_ids):
            print(f"review-log:{log_name}: missing {id_field}"); ok = False
        duplicate_ids = {value for value in entry_ids if entry_ids.count(value) > 1}
        disclosures = payload.get("legacy_duplicate_id_disclosures", [])
        disclosed_ids = {item.get("entry_id") for item in disclosures}
        if duplicate_ids != disclosed_ids:
            print(f"review-log:{log_name}: duplicate IDs lack exact legacy disclosure"); ok = False
        for disclosure in disclosures:
            correction = next((item for item in entries if item.get(id_field) == disclosure.get("correction_entry_id")), None)
            if (entry_ids.count(disclosure.get("entry_id")) != disclosure.get("occurrences")
                    or correction is None
                    or correction.get("supersedes") != disclosure.get("entry_id")
                    or not (correction.get("correction_reason") or correction.get("rationale"))):
                print(f"review-log:{log_name}: invalid legacy duplicate correction disclosure"); ok = False
        for entry in entries:
            if entry.get("supersedes") and not any(entry.get(field) for field in ("correction_reason", "disposition_rationale", "rationale")):
                print(f"review-log:{log_name}: correction missing an explanation"); ok = False
    repositories = registry["repositories"]
    components = registry["components"]
    ids = [r["repository_id"] for r in repositories]
    names = [r["full_name"].casefold() for r in repositories]
    if len(ids) != len(set(ids)): print("registry: duplicate repository_id"); ok = False
    if len(names) != len(set(names)): print("registry: duplicate full_name"); ok = False
    repo_ids = set(ids)
    for rel in registry["relationships"]:
        for key in ("from_repository_id", "to_repository_id"):
            if rel[key] not in repo_ids: print(f"relationship {rel['relationship_id']}: unknown {key}"); ok = False
    artifact_id_list = [a["artifact_id"] for a in registry["artifacts"]]
    artifact_ids = set(artifact_id_list)
    if len(artifact_id_list) != len(artifact_ids): print("registry: duplicate artifact_id"); ok = False
    for artifact in registry["artifacts"]:
        if artifact["repository_id"] not in repo_ids: print(f"artifact {artifact['artifact_id']}: unknown repository"); ok = False
    component_ids = [c["component_id"] for c in components]
    if len(component_ids) != len(set(component_ids)): print("registry: duplicate component_id"); ok = False
    for component in components:
        if any(aid not in artifact_ids for aid in component["source_artifact_ids"]): print(f"component {component['component_id']}: unknown source artifact"); ok = False
        if any(target not in repo_ids for target in component["potential_target_repository_ids"]): print(f"component {component['component_id']}: unknown target repository"); ok = False
    for candidate in registry["contribution_candidates"]:
        if candidate["target_repository_id"] not in repo_ids: print(f"candidate {candidate['candidate_id']}: unknown target"); ok = False
        if candidate["source_artifact_id"] not in artifact_ids: print(f"candidate {candidate['candidate_id']}: unknown source artifact"); ok = False
    print(f"repositories={len(repositories)} snapshots={len(snapshots)} artifact_indexes={len(indexes)}")
    print(f"reviewed_artifacts={len(registry['artifacts'])} components={len(components)} contribution_candidates={len(registry['contribution_candidates'])}")
    print("validation=PASS" if ok else "validation=FAIL")
    return 0 if ok else 1
if __name__ == "__main__": sys.exit(main())
