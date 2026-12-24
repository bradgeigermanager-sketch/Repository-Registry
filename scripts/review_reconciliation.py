#!/usr/bin/env python3
"""Record human review decisions for a reconciliation report without applying changes."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return value


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def review_report(report: dict[str, Any], registry: dict[str, Any],
                  decisions: dict[str, Any], reviewer: str,
                  decision_at: str | None = None) -> dict[str, Any]:
    if not reviewer.strip():
        raise ValueError("reviewer must be a non-empty identifier")
    if report.get("report_type") != "registry_reconciliation":
        raise ValueError("input is not a registry reconciliation report")
    decision_rows = decisions.get("decisions")
    if not isinstance(decision_rows, list):
        raise ValueError("decisions must be an array")

    proposals = report.get("proposals", [])
    by_id: dict[str, dict[str, Any]] = {}
    for proposal in proposals:
        proposal_id = proposal.get("proposal_id")
        if not proposal_id or proposal_id in by_id:
            raise ValueError("report contains missing or duplicate proposal IDs")
        by_id[proposal_id] = proposal

    stale_keys = {(item.get("repository_id"), item.get("endpoint"))
                  for item in report.get("stale", []) if isinstance(item, dict)}
    repo_by_id = {r.get("repository_id"): r for r in registry.get("repositories", [])
                  if r.get("repository_id")}
    if len(repo_by_id) != len(registry.get("repositories", [])):
        raise ValueError("registry repository IDs are missing or duplicated")

    seen: set[str] = set()
    results: list[dict[str, Any]] = []
    accepted: list[dict[str, Any]] = []
    rejected = 0
    blocked = 0
    for row in decision_rows:
        if not isinstance(row, dict):
            raise ValueError("each decision must be an object")
        proposal_id = row.get("proposal_id")
        decision = row.get("decision")
        rationale = row.get("rationale", "")
        if proposal_id not in by_id:
            raise ValueError(f"unknown proposal_id: {proposal_id}")
        if proposal_id in seen:
            raise ValueError(f"duplicate decision for proposal_id: {proposal_id}")
        if decision not in ("accept", "reject"):
            raise ValueError(f"decision for {proposal_id} must be accept or reject")
        if not isinstance(rationale, str) or not rationale.strip():
            raise ValueError(f"decision for {proposal_id} requires a rationale")
        seen.add(proposal_id)
        proposal = by_id[proposal_id]
        repository = repo_by_id.get(proposal.get("repository_id"))
        if repository is None:
            status = "blocked_repository_missing"
            blocked += 1
        elif decision == "accept" and (proposal.get("repository_id"), proposal.get("evidence_endpoint")) in stale_keys:
            status = "blocked_stale_evidence"
            blocked += 1
        elif decision == "accept" and repository.get(proposal.get("field")) != proposal.get("current_value"):
            status = "blocked_precondition_changed"
            blocked += 1
        elif decision == "accept":
            status = "accepted_for_change_set"
            accepted.append({
                "proposal_id": proposal_id,
                "repository_id": proposal["repository_id"],
                "full_name": proposal["full_name"],
                "field": proposal["field"],
                "expected_current_value": proposal.get("current_value"),
                "new_value": proposal.get("observed_value"),
                "evidence_endpoint": proposal.get("evidence_endpoint"),
                "observed_at": proposal.get("observed_at"),
                "source_batch": proposal.get("source_batch"),
                "rationale": rationale
            })
        else:
            status = "rejected"
            rejected += 1
        results.append({
            "proposal_id": proposal_id,
            "decision": decision,
            "status": status,
            "rationale": rationale,
            "reviewer": reviewer
        })

    report_hash = hashlib.sha256(canonical_json(report).encode("utf-8")).hexdigest()
    return {
        "schema_version": "1.0.0",
        "record_type": "reconciliation_review",
        "decision_at": decision_at or datetime.now(timezone.utc).isoformat(),
        "reviewer": reviewer,
        "source_report_sha256": report_hash,
        "source_registry_id": report.get("source_registry_id"),
        "source_batch_files": report.get("source_batch_files", []),
        "canonical_registry_mutated": False,
        "summary": {
            "decisions_recorded": len(results),
            "accepted_for_change_set": len(accepted),
            "rejected": rejected,
            "blocked": blocked,
            "undecided_proposals": len(proposals) - len(seen)
        },
        "decisions": results,
        "accepted_change_set": accepted
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True)
    parser.add_argument("--registry", default="registry/registry.json")
    parser.add_argument("--decisions", required=True,
                        help="JSON object with decisions: [{proposal_id, decision, rationale}]")
    parser.add_argument("--reviewer", required=True)
    parser.add_argument("--output-dir", default="registry/reconciliation/reviews")
    args = parser.parse_args()

    report = load_json(Path(args.report))
    registry = load_json(Path(args.registry))
    decisions = load_json(Path(args.decisions))
    record = review_report(report, registry, decisions, args.reviewer)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = Path(args.output_dir) / f"review-{stamp}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite review record: {output}")
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"review_path": output.as_posix(), "summary": record["summary"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
