import json
from pathlib import Path
from jsonschema import Draft202012Validator
import pytest

from scripts.review_reconciliation import review_report
from scripts.reconcile_registry import reconcile


def sample_registry():
    return {
        "registry_id": "registry:test",
        "repositories": [{
            "repository_id": "github:1", "full_name": "owner/repo",
            "default_branch": "main", "latest_inspected_commit": "oldsha"
        }]
    }


def sample_report(registry):
    observation = {
        "repository_id": "github:1", "full_name": "owner/repo",
        "endpoints": {
            "metadata": {"status": "success", "observed_at": "2026-12-19T12:00:00+00:00",
                         "data": {"default_branch": "develop"}},
            "branches": {"status": "success", "observed_at": "2026-12-19T12:00:00+00:00",
                         "data": {"names": [], "pagination_complete": True}},
            "latest_commit": {"status": "success", "observed_at": "2026-12-19T12:00:00+00:00",
                              "data": {"sha": "newsha"}},
            "open_pulls": {"status": "success", "observed_at": "2026-12-19T12:00:00+00:00",
                           "data": {"items": [], "pagination_complete": True}},
            "open_issues": {"status": "success", "observed_at": "2026-12-19T12:00:00+00:00",
                            "data": {"items": [], "pagination_complete": True}},
            "ci_runs": {"status": "success", "observed_at": "2026-12-19T12:00:00+00:00",
                        "data": {"runs": [], "pagination_complete": True}}
        }
    }
    return reconcile(registry, [observation], ["batch-1"],
                     generated_at="2026-12-19T13:00:00+00:00")


def test_acceptance_creates_change_set_but_does_not_mutate_registry():
    registry = sample_registry()
    before = repr(registry)
    report = sample_report(registry)
    proposal = next(p for p in report["proposals"] if p["field"] == "default_branch")
    result = review_report(report, registry, {"decisions": [{
        "proposal_id": proposal["proposal_id"], "decision": "accept",
        "rationale": "Confirmed against current repository metadata."
    }]}, reviewer="reviewer-1", decision_at="2026-12-19T14:00:00+00:00")
    assert result["summary"]["accepted_for_change_set"] == 1
    assert result["accepted_change_set"][0]["new_value"] == "develop"
    assert result["canonical_registry_mutated"] is False
    assert repr(registry) == before


def test_reject_requires_rationale_and_is_recorded():
    registry = sample_registry()
    report = sample_report(registry)
    proposal = report["proposals"][0]
    result = review_report(report, registry, {"decisions": [{
        "proposal_id": proposal["proposal_id"], "decision": "reject",
        "rationale": "The source observation is not sufficiently authoritative."
    }]}, reviewer="reviewer-1")
    assert result["summary"]["rejected"] == 1
    assert result["accepted_change_set"] == []


def test_acceptance_is_blocked_when_canonical_precondition_changed():
    registry = sample_registry()
    report = sample_report(registry)
    proposal = next(p for p in report["proposals"] if p["field"] == "default_branch")
    registry["repositories"][0]["default_branch"] = "release"
    result = review_report(report, registry, {"decisions": [{
        "proposal_id": proposal["proposal_id"], "decision": "accept",
        "rationale": "Reviewed evidence."
    }]}, reviewer="reviewer-1")
    assert result["summary"]["blocked"] == 1
    assert result["accepted_change_set"] == []
    assert result["decisions"][0]["status"] == "blocked_precondition_changed"


def test_unknown_or_duplicate_proposal_decisions_are_rejected():
    registry = sample_registry()
    report = sample_report(registry)
    with pytest.raises(ValueError, match="unknown proposal_id"):
        review_report(report, registry, {"decisions": [{
            "proposal_id": "not-real", "decision": "accept", "rationale": "test"
        }]}, reviewer="reviewer-1")
    proposal = report["proposals"][0]
    with pytest.raises(ValueError, match="duplicate decision"):
        review_report(report, registry, {"decisions": [
            {"proposal_id": proposal["proposal_id"], "decision": "reject", "rationale": "one"},
            {"proposal_id": proposal["proposal_id"], "decision": "reject", "rationale": "two"}
        ]}, reviewer="reviewer-1")



def test_review_record_matches_schema():
    registry = sample_registry()
    report = sample_report(registry)
    proposal = report["proposals"][0]
    result = review_report(report, registry, {"decisions": [{
        "proposal_id": proposal["proposal_id"], "decision": "reject",
        "rationale": "Not accepted in this review."
    }]}, reviewer="reviewer-1", decision_at="2026-12-19T14:00:00+00:00")
    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root / "schemas/reconciliation-review.schema.json").read_text(encoding="utf-8"))
    assert not list(Draft202012Validator(schema).iter_errors(result))



def test_acceptance_is_blocked_when_proposal_evidence_is_stale():
    registry = sample_registry()
    report = sample_report(registry)
    proposal = next(p for p in report["proposals"] if p["field"] == "default_branch")
    report["stale"] = [{
        "repository_id": "github:1", "endpoint": "metadata",
        "observed_at": "2026-10-01T12:00:00+00:00",
        "reason": "older_than_threshold"
    }]
    result = review_report(report, registry, {"decisions": [{
        "proposal_id": proposal["proposal_id"], "decision": "accept",
        "rationale": "Reviewed proposal."
    }]}, reviewer="reviewer-1")
    assert result["summary"]["blocked"] == 1
    assert result["decisions"][0]["status"] == "blocked_stale_evidence"
    assert result["accepted_change_set"] == []
