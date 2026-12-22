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


def test_review_ledgers_exist_and_have_unique_stable_ids():
    specs = [
        ("registry/logs/changelog.json", "changelog", "entry_id"),
        ("registry/logs/recommendations.json", "recommendations", "recommendation_id"),
        ("registry/logs/ideas.json", "ideas_scratchpad", "idea_id"),
        ("registry/logs/runs.json", "review_runs", "run_id"),
    ]
    for path, log_type, id_field in specs:
        payload = read(path)
        assert payload["log_type"] == log_type
        ids = [entry[id_field] for entry in payload["entries"]]
        assert all(ids)
        duplicates = {value for value in ids if ids.count(value) > 1}
        disclosures = payload.get("legacy_duplicate_id_disclosures", [])
        assert duplicates == {item["entry_id"] for item in disclosures}
        for disclosure in disclosures:
            correction = next(entry for entry in payload["entries"] if entry[id_field] == disclosure["correction_entry_id"])
            assert ids.count(disclosure["entry_id"]) == disclosure["occurrences"]
            assert correction["supersedes"] == disclosure["entry_id"]
            assert correction.get("correction_reason") or correction.get("rationale")


def test_registry_points_to_all_review_ledgers():
    index = read("registry/registry.json")["log_index"]
    assert index["changelog"] == "registry/logs/changelog.json"
    assert index["recommendations"] == "registry/logs/recommendations.json"
    assert index["ideas_scratchpad"] == "registry/logs/ideas.json"
    assert index["review_runs"] == "registry/logs/runs.json"



def test_superseded_inventory_snapshot_is_preserved_and_replaced_by_valid_correction():
    old_path = "registry/inventory/snapshots/2026-12-18-public-search-1815.json"
    corrected_path = "registry/inventory/snapshots/2026-12-18-public-search-correction-001.json"
    old = read(old_path)
    corrected = read(corrected_path)
    assert old["inventory_id"] == corrected["supersedes_inventory_id"]
    assert Path(ROOT / old_path).exists()
    assert corrected["correction_reason"]
    assert not list(Draft202012Validator(read("schemas/inventory-snapshot.schema.json")).iter_errors(corrected))
    assert len(corrected["repositories"]) == corrected["pagination"]["total"]


def test_review_corrections_have_explanations():
    payload = read("registry/logs/recommendations.json")
    for entry in payload["entries"]:
        if entry.get("supersedes"):
            assert entry.get("correction_reason") or entry.get("disposition_rationale") or entry.get("rationale")


def test_latest_public_search_snapshot_reconciles_stable_repository_ids():
    snapshot = read("registry/inventory/snapshots/2026-12-19-public-search-reconciliation-001.json")
    registry = read("registry/registry.json")
    assert snapshot["completeness"] == "partial"
    assert snapshot["pagination"]["pagination_exhausted"] is True
    assert [page["returned"] for page in snapshot["pagination"]["pages"]] == [100, 91, 0]
    snapshot_ids = {item["repository_id"] for item in snapshot["repositories"]}
    registry_ids = {item["repository_id"] for item in registry["repositories"]}
    assert len(snapshot_ids) == 191
    assert snapshot_ids == registry_ids
    assert snapshot["reconciliation"]["matched_registry_ids"] == 191
    assert snapshot["reconciliation"]["search_ids_missing_from_registry"] == []
    assert snapshot["reconciliation"]["registry_ids_missing_from_search"] == []
    assert registry["inventory_observations"][-1]["inventory_id"] == snapshot["inventory_id"]


def test_inventory_observation_reports_enrichment_coverage_gaps():
    registry = read("registry/registry.json")
    metrics = registry["inventory_observations"][-1]["coverage_metrics"]
    assert metrics["repositories"] == 191
    assert metrics["latest_commit_observations"] == 5
    assert metrics["branch_observations"] == 5
    assert metrics["open_pr_observations"] == 5
    assert metrics["open_issue_observations"] == 5
    assert metrics["ci_observations"] == 3
    assert metrics["full_api_metadata"] == 8
