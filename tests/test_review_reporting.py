import json
from pathlib import Path

from jsonschema import Draft202012Validator

from scripts.review_reporting import build_index, render_report


def sample_run():
    return {
        "run_id": "RUN-TEST-001",
        "trigger": "manual_validation",
        "started_at": "2026-12-21T12:00:00Z",
        "completed_at": None,
        "overall_outcome": "partial",
        "lane_coverage": [
            {"workstream": "A", "coverage_state": "not_attempted", "coverage_refs": ["COV-A"], "summary": "Not attempted"}
        ],
        "inventory_coverage": {
            "scope": "test only", "completeness": "unknown", "repository_count": 0,
            "pages_attempted": 0, "pagination_exhausted": False, "limitations": ["No inventory"]
        },
        "evidence_refs": ["EV-1"], "finding_refs": ["F-1"],
        "recommendation_refs": [], "validation_refs": [], "change_refs": [],
        "ledger_persistence": {"readback_verified": False},
        "blockers": ["CI not observed"]
    }


def test_index_is_deterministic_and_derived(tmp_path):
    run_dir = tmp_path / "reviews" / "RUN-TEST-001"
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps(sample_run()), encoding="utf-8")
    (run_dir / "findings.json").write_text(json.dumps([{"finding_id": "F-1"}]), encoding="utf-8")
    index = build_index(tmp_path / "reviews")
    assert index["run_count"] == 1
    assert index["runs"][0]["run_id"] == "RUN-TEST-001"
    assert index["runs"][0]["record_counts"]["findings"] == 1
    assert index == build_index(tmp_path / "reviews")
    schema = json.loads((Path(__file__).resolve().parents[1] / "schemas" / "review-index.schema.json").read_text())
    assert list(Draft202012Validator(schema).iter_errors(index)) == []


def test_report_preserves_partial_and_pending_statuses():
    bundle = {"run": sample_run(), "findings": [], "recommendations": [], "validations": []}
    report = render_report(bundle)
    assert "Outcome:** partial" in report
    assert "Pagination exhausted:** False" in report
    assert "CI not observed" in report
    bundle["validations"] = [{"validation_id": "VAL-1", "status": "pending", "result_summary": "waiting for CI"}]
    report = render_report(bundle)
    assert "pending — waiting for CI" in report
    assert "does not upgrade partial coverage" in report


def test_index_output_matches_schema():
    from scripts.review_reporting import INDEX_SCHEMA, read_json
    schema = read_json(INDEX_SCHEMA, {})
    sample = {
        "index_schema_version": "1.0.0",
        "projection_type": "derived_review_index",
        "source_of_truth": "registry/reviews/<run_id>/*.json and registry/logs/*.json",
        "generated_from": "local_registry_checkout",
        "run_count": 0,
        "runs": []
    }
    assert list(Draft202012Validator(schema).iter_errors(sample)) == []


def test_dashboard_exposes_read_only_filters_and_record_links():
    dashboard = Path(__file__).resolve().parents[1] / "dashboard" / "index.html"
    source = dashboard.read_text(encoding="utf-8")
    assert 'const INDEX_URL="../registry/indexes/review-index.json"' in source
    assert 'id="search"' in source
    assert 'id="outcome"' in source
    assert 'id="workstream"' in source
    assert 'id="coverage"' in source
    assert "run.json" in source and "findings.json" in source and "validations.json" in source
    assert "source-of-truth rule" in source.lower()
    assert 'const REGISTRY_URL="../registry/registry.json"' in source
    assert 'id="relationshipSearch"' in source
    assert 'id="relationshipStatus"' in source
    assert "potential target" in source.lower()
    assert "reuse constraints" in source.lower()
