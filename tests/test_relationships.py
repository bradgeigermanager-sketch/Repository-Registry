import copy
import json
from pathlib import Path

from scripts.validate_relationships import validate_relationships

ROOT = Path(__file__).resolve().parents[1]


def registry():
    return json.loads((ROOT / "registry/registry.json").read_text(encoding="utf-8"))


def test_current_relationship_catalog_passes_integrity_checks():
    data = registry()
    assert len(data["relationships"]) == 7
    assert all(item["status"] == "candidate" for item in data["relationships"])
    assert validate_relationships(data) == []


def test_relationship_cannot_reference_unknown_repository():
    data = registry()
    data["relationships"][0]["to_repository_id"] = "github:missing"
    assert any("unknown target repository" in error for error in validate_relationships(data))


def test_relationship_evidence_must_resolve_to_source_artifact():
    data = registry()
    data["relationships"][0]["evidence_refs"] = ["artifact:missing"]
    assert any("unresolved evidence artifact" in error for error in validate_relationships(data))


def test_relationship_evidence_must_belong_to_source_repository():
    data = registry()
    target_artifact = dict(data["artifacts"][0])
    target_artifact["artifact_id"] = "synthetic-target-artifact"
    target_artifact["repository_id"] = data["relationships"][0]["to_repository_id"]
    data["artifacts"].append(target_artifact)
    data["relationships"][0]["evidence_refs"] = [target_artifact["artifact_id"]]
    assert any("not owned by the source repository" in error for error in validate_relationships(data))


def test_validated_relationship_requires_passed_validation_evidence():
    data = registry()
    data["relationships"][0]["status"] = "validated"
    assert any("validated status requires a passed validation record" in error for error in validate_relationships(data))


def test_duplicate_directed_edge_is_rejected():
    data = registry()
    duplicate = copy.deepcopy(data["relationships"][0])
    duplicate["relationship_id"] = "REL-DUPLICATE-001"
    data["relationships"].append(duplicate)
    assert any("duplicate directed edge/type" in error for error in validate_relationships(data))


def test_source_and_target_artifacts_must_match_edge_endpoints():
    data = registry()
    rel = data["relationships"][0]
    target_artifact = dict(data["artifacts"][0])
    target_artifact["artifact_id"] = "synthetic-target-artifact"
    target_artifact["repository_id"] = rel["to_repository_id"]
    data["artifacts"].append(target_artifact)
    rel["source_artifact_ids"] = [target_artifact["artifact_id"]]
    assert any("source artifact" in error and "belongs to another repository" in error for error in validate_relationships(data))
