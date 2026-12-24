import json
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]

def read(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))

def test_registry_matches_schema():
    assert not list(Draft202012Validator(read("schemas/registry.schema.json")).iter_errors(read("registry/registry.json")))

def test_inventory_is_explicitly_partial():
    data = read("registry/inventory/snapshots/2026-12-18-initial.json")
    assert data["completeness"] == "partial"
    assert data["returned_count"] == 100

def test_research_papers_index_is_inventory_not_review():
    data = read("registry/artifacts/research-papers-index.json")
    assert data["total_files"] == len(data["artifacts"])
    assert data["coverage_status"] == "inventory_only_content_not_reviewed"

def test_repository_ids_and_names_are_unique():
    repos = read("registry/registry.json")["repositories"]
    assert len({r["repository_id"] for r in repos}) == len(repos)
    assert len({r["full_name"].casefold() for r in repos}) == len(repos)

def test_research_papers_artifact_records_have_blob_identity():
    data = read("registry/artifacts/research-papers-index.json")
    assert all(a["blob_sha"] and a["path"] for a in data["artifacts"])

def test_artifact_ids_are_unique():
    artifacts = read("registry/registry.json")["artifacts"]
    assert len({a["artifact_id"] for a in artifacts}) == len(artifacts)

def test_contribution_candidates_resolve_source_and_target():
    registry = read("registry/registry.json")
    repo_ids = {r["repository_id"] for r in registry["repositories"]}
    artifact_ids = {a["artifact_id"] for a in registry["artifacts"]}
    for candidate in registry["contribution_candidates"]:
        assert candidate["target_repository_id"] in repo_ids
        assert candidate["source_artifact_id"] in artifact_ids

def test_component_ids_are_unique_and_references_resolve():
    registry = read("registry/registry.json")
    repo_ids = {r["repository_id"] for r in registry["repositories"]}
    artifact_ids = {a["artifact_id"] for a in registry["artifacts"]}
    components = registry["components"]
    assert len({c["component_id"] for c in components}) == len(components)
    for component in components:
        assert set(component["source_artifact_ids"]) <= artifact_ids
        assert set(component["potential_target_repository_ids"]) <= repo_ids


def test_owner_inventory_snapshot_matches_canonical_repository_ids():
    snapshot = read("registry/inventory/snapshots/2026-12-24-owner-inventory.json")
    registry = read("registry/registry.json")
    assert snapshot["completeness"] == "complete"
    assert snapshot["returned_count"] == 195
    assert len(snapshot["repositories"]) == 195
    assert {r["repository_id"] for r in snapshot["repositories"]} == {
        r["repository_id"] for r in registry["repositories"]
    }

def test_recently_reconciled_owner_repositories_are_present():
    names = {r["name"] for r in read("registry/registry.json")["repositories"]}
    assert {"legal-skills-open", "legal_eval", "ancestry-and-kinship-tools", "law-films-syllabus"} <= names
