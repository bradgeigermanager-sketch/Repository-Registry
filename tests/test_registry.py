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
