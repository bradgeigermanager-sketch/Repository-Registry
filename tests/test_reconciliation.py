import json
from pathlib import Path
from jsonschema import Draft202012Validator

from scripts.reconcile_registry import reconcile


def base_registry():
    return {
        "registry_id": "registry:test",
        "repositories": [{
            "repository_id": "github:1", "full_name": "owner/repo",
            "default_branch": "main", "primary_language": None,
            "visibility": "public", "archived": False, "disabled": False,
            "license": None, "latest_inspected_commit": "oldsha"
        }]
    }


def complete_observation(rid="github:1", observed_at="2026-12-19T12:00:00+00:00"):
    return {
        "repository_id": rid, "full_name": "owner/repo",
        "endpoints": {
            "metadata": {"status": "success", "observed_at": observed_at,
                         "data": {"default_branch": "develop", "language": "Python",
                                  "visibility": "public", "archived": False, "disabled": False}},
            "branches": {"status": "success", "observed_at": observed_at,
                         "data": {"names": ["develop"], "pagination_complete": True}},
            "latest_commit": {"status": "success", "observed_at": observed_at,
                              "data": {"sha": "newsha"}},
            "open_pulls": {"status": "success", "observed_at": observed_at,
                           "data": {"items": [], "pagination_complete": True}},
            "open_issues": {"status": "success", "observed_at": observed_at,
                            "data": {"items": [], "pagination_complete": True}},
            "ci_runs": {"status": "success", "observed_at": observed_at,
                        "data": {"runs": [], "pagination_complete": True}}
        }
    }


def test_reconciliation_proposes_changes_without_mutating_registry():
    registry = base_registry()
    before = repr(registry)
    report = reconcile(registry, [complete_observation()], ["batch-1"],
                       generated_at="2026-12-19T13:00:00+00:00")
    fields = {item["field"] for item in report["proposals"]}
    assert {"default_branch", "primary_language", "latest_inspected_commit"} <= fields
    assert report["coverage"]["repositories_with_all_endpoint_families_successful"] == 1
    assert report["policy"]["canonical_registry_mutated"] is False
    assert repr(registry) == before


def test_failed_endpoint_is_unavailable_not_a_deletion_or_empty_value():
    observation = complete_observation()
    observation["endpoints"]["open_issues"] = {
        "status": "error", "observed_at": "2026-12-19T12:00:00+00:00",
        "error": "permission denied", "http_status": 403
    }
    report = reconcile(base_registry(), [observation], ["batch-1"],
                       generated_at="2026-12-19T13:00:00+00:00")
    assert any(x["endpoint"] == "open_issues" for x in report["unavailable"])
    assert report["coverage"]["repositories_with_all_endpoint_families_successful"] == 0
    assert not any(x["field"] == "open_issues" for x in report["proposals"])


def test_truncated_collection_does_not_count_as_successful_coverage():
    observation = complete_observation()
    observation["endpoints"]["branches"]["data"]["pagination_complete"] = False
    report = reconcile(base_registry(), [observation], ["batch-1"],
                       generated_at="2026-12-19T13:00:00+00:00")
    assert any(x["status"] == "truncated_collection" for x in report["unavailable"])
    assert report["coverage"]["endpoint_incomplete_counts"]["branches"] == 1
    assert report["coverage"]["repositories_with_all_endpoint_families_successful"] == 0


def test_unmatched_stable_identity_is_quarantined_for_review():
    report = reconcile(base_registry(), [complete_observation("github:999")], ["batch-1"])
    assert report["summary"]["unmatched_repository_identities"] == 1
    assert report["unmatched_identities"][0]["disposition"] == "unmatched_identity_review_required"
    assert report["proposals"] == []


def test_same_timestamp_disagreement_is_reported_as_conflict():
    first = complete_observation()
    second = complete_observation()
    second["endpoints"]["metadata"]["data"]["default_branch"] = "release"
    report = reconcile(base_registry(), [first, second], ["batch-1", "batch-2"],
                       generated_at="2026-12-19T13:00:00+00:00")
    assert any(x["endpoint"] == "metadata" and
               x["conflict_type"] == "same_timestamp_disagreement" for x in report["conflicts"])
    assert not any(x["field"] == "default_branch" for x in report["proposals"])


def test_old_observations_are_marked_stale():
    observation = complete_observation(observed_at="2026-10-01T12:00:00+00:00")
    report = reconcile(base_registry(), [observation], ["batch-1"],
                       stale_after_days=30, generated_at="2026-12-19T13:00:00+00:00")
    assert len(report["stale"]) == 6


def test_authoritative_empty_topics_can_be_proposed_as_a_real_change():
    registry = base_registry()
    registry["repositories"][0]["topics"] = ["legacy-topic"]
    observation = complete_observation()
    observation["endpoints"]["metadata"]["data"]["topics"] = []
    report = reconcile(registry, [observation], ["batch-1"],
                       generated_at="2026-12-19T13:00:00+00:00")
    proposal = next(item for item in report["proposals"] if item["field"] == "topics")
    assert proposal["current_value"] == ["legacy-topic"]
    assert proposal["observed_value"] == []


def test_reconciliation_report_matches_schema():
    root = Path(__file__).resolve().parents[1]
    registry = base_registry()
    report = reconcile(registry, [complete_observation()], ["batch-1"],
                       generated_at="2026-12-19T13:00:00+00:00")
    schema = json.loads((root / "schemas/reconciliation-report.schema.json").read_text(encoding="utf-8"))
    assert not list(Draft202012Validator(schema).iter_errors(report))
