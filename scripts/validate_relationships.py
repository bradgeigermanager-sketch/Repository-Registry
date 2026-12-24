#!/usr/bin/env python3
"""Validate repository relationship records and their graph references."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas" / "repository-relationship.schema.json"
DEFAULT_REGISTRY = ROOT / "registry" / "registry.json"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_relationships(registry: dict, schema: dict | None = None) -> list[str]:
    schema = schema or load(SCHEMA)
    validator = Draft202012Validator(schema)
    errors: list[str] = []
    repositories = {item["repository_id"]: item for item in registry.get("repositories", [])}
    artifacts = {item["artifact_id"]: item for item in registry.get("artifacts", [])}
    relationships = registry.get("relationships", [])
    relationship_ids = [item.get("relationship_id") for item in relationships]
    if len(relationship_ids) != len(set(relationship_ids)):
        errors.append("registry: duplicate relationship_id")
    edge_keys = set()
    event_ids = set()
    for rel in relationships:
        rid = rel.get("relationship_id", "<unknown>")
        for error in validator.iter_errors(rel):
            errors.append(f"relationship {rid}: {'/'.join(map(str, error.path))}: {error.message}")
        source = rel.get("from_repository_id")
        target = rel.get("to_repository_id")
        if source not in repositories:
            errors.append(f"relationship {rid}: unknown source repository {source}")
        if target not in repositories:
            errors.append(f"relationship {rid}: unknown target repository {target}")
        if source and target and source == target:
            errors.append(f"relationship {rid}: self-referential repository edge is not allowed")
        key = (source, target, rel.get("relationship_type"))
        if key in edge_keys:
            errors.append(f"relationship {rid}: duplicate directed edge/type {key}")
        edge_keys.add(key)
        refs = rel.get("evidence_refs", [])
        if not refs:
            errors.append(f"relationship {rid}: at least one evidence artifact is required")
        for artifact_id in refs:
            artifact = artifacts.get(artifact_id)
            if artifact is None:
                errors.append(f"relationship {rid}: unresolved evidence artifact {artifact_id}")
            elif source and artifact.get("repository_id") != source:
                errors.append(f"relationship {rid}: evidence artifact {artifact_id} is not owned by the source repository")
        for artifact_id in rel.get("source_artifact_ids", []):
            artifact = artifacts.get(artifact_id)
            if artifact is None:
                errors.append(f"relationship {rid}: unresolved source artifact {artifact_id}")
            elif source and artifact.get("repository_id") != source:
                errors.append(f"relationship {rid}: source artifact {artifact_id} belongs to another repository")
        for artifact_id in rel.get("target_artifact_ids", []):
            artifact = artifacts.get(artifact_id)
            if artifact is None:
                errors.append(f"relationship {rid}: unresolved target artifact {artifact_id}")
            elif target and artifact.get("repository_id") != target:
                errors.append(f"relationship {rid}: target artifact {artifact_id} belongs to another repository")
        validation = rel.get("validation")
        if rel.get("status") == "validated":
            if not validation or validation.get("status") != "passed":
                errors.append(f"relationship {rid}: validated status requires a passed validation record")
        if validation:
            for artifact_id in validation.get("evidence_refs", []):
                if artifact_id not in artifacts:
                    errors.append(f"relationship {rid}: unresolved validation artifact {artifact_id}")
        for event in rel.get("status_history", []):
            event_id = event.get("event_id")
            if event_id in event_ids:
                errors.append(f"relationship {rid}: duplicate status_history event_id {event_id}")
            event_ids.add(event_id)
            for artifact_id in event.get("evidence_refs", []):
                if artifact_id not in artifacts:
                    errors.append(f"relationship {rid}: unresolved history evidence artifact {artifact_id}")
        supersedes = rel.get("supersedes_relationship_id")
        duplicate_of = rel.get("duplicate_of_relationship_id")
        for relation_ref in (supersedes, duplicate_of):
            if relation_ref and relation_ref not in set(relationship_ids):
                errors.append(f"relationship {rid}: unresolved relationship history reference {relation_ref}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    args = parser.parse_args()
    registry = load(args.registry)
    errors = validate_relationships(registry)
    for error in errors:
        print(error)
    print(f"relationships={len(registry.get('relationships', []))} components={len(registry.get('components', []))}")
    print("relationship_validation=PASS" if not errors else "relationship_validation=FAIL")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
