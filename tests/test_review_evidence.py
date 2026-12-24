import json
from pathlib import Path
from jsonschema import Draft202012Validator
from scripts.validate_review_evidence import SCHEMAS, SCHEMA_DIR, validate_bundle

ROOT = Path(__file__).resolve().parents[1]

def read(name):
    return json.loads((ROOT / "fixtures/review-system" / name).read_text(encoding="utf-8"))

def test_fixture_records_match_their_schemas():
    bundle = {key: read(filename) for key, filename in [
        ("run", "run.json"), ("evidence", "evidence.json"), ("findings", "findings.json"),
        ("coverage", "coverage.json"), ("validations", "validations.json"),
        ("recommendations", "recommendations.json")
    ]}
    for bundle_key, (record_label, schema_name) in SCHEMAS.items():
        values = bundle[bundle_key] if isinstance(bundle[bundle_key], list) else [bundle[bundle_key]]
        for item in values:
            assert not list(Draft202012Validator(json.loads((SCHEMA_DIR / schema_name).read_text())).iter_errors(item))
    assert validate_bundle(bundle) == []

def test_missing_evidence_reference_is_rejected():
    bundle = {key: read(filename) for key, filename in [
        ("run", "run.json"), ("evidence", "evidence.json"), ("findings", "findings.json"),
        ("coverage", "coverage.json"), ("validations", "validations.json"),
        ("recommendations", "recommendations.json")
    ]}
    bundle["findings"][0]["evidence_refs"] = ["EVIDENCE-DOES-NOT-EXIST"]
    assert any("missing evidence" in error for error in validate_bundle(bundle))

def test_complete_run_cannot_claim_partial_inventory_or_unverified_ledgers():
    bundle = {key: read(filename) for key, filename in [
        ("run", "run.json"), ("evidence", "evidence.json"), ("findings", "findings.json"),
        ("coverage", "coverage.json"), ("validations", "validations.json"),
        ("recommendations", "recommendations.json")
    ]}
    bundle["run"]["overall_outcome"] = "complete"
    bundle["run"]["inventory_coverage"]["completeness"] = "partial"
    assert any("incomplete inventory" in error for error in validate_bundle(bundle))

def test_missing_coverage_reference_is_rejected():
    bundle = {key: read(filename) for key, filename in [
        ("run", "run.json"), ("evidence", "evidence.json"), ("findings", "findings.json"),
        ("coverage", "coverage.json"), ("validations", "validations.json"),
        ("recommendations", "recommendations.json")
    ]}
    bundle["run"]["lane_coverage"][4]["coverage_refs"] = ["COV-DOES-NOT-EXIST"]
    assert any("missing coverage" in error for error in validate_bundle(bundle))

def test_duplicate_workstream_coverage_is_rejected():
    bundle = {key: read(filename) for key, filename in [
        ("run", "run.json"), ("evidence", "evidence.json"), ("findings", "findings.json"),
        ("coverage", "coverage.json"), ("validations", "validations.json"),
        ("recommendations", "recommendations.json")
    ]}
    bundle["run"]["lane_coverage"][6]["workstream"] = "F"
    assert any("exactly one coverage declaration" in error for error in validate_bundle(bundle))

def test_cross_run_evidence_is_rejected():
    bundle = {key: read(filename) for key, filename in [
        ("run", "run.json"), ("evidence", "evidence.json"), ("findings", "findings.json"),
        ("coverage", "coverage.json"), ("validations", "validations.json"),
        ("recommendations", "recommendations.json")
    ]}
    bundle["evidence"][0]["run_id"] = "RUN-OTHER"
    assert any("mismatched run_id" in error for error in validate_bundle(bundle))
