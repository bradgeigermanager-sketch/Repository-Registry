#!/usr/bin/env python3
"""Create a deterministic, read-only work queue for portal adoption assessment."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

ASSESSMENT_STEPS = [
    "inspect repository metadata, default branch, archive state and visibility",
    "inspect README, top-level tree, documentation, schemas, tests and source layout",
    "inspect existing GitHub Pages and Actions workflows before proposing changes",
    "identify sensitive content and define explicit portal exclusions",
    "draft repository-specific navigation metadata only from inspected evidence",
    "prepare a preview-only pull request; do not merge or deploy",
]


def eligible(record: dict) -> tuple[bool, str]:
    if record.get("status") != "not_assessed":
        return False, "already_assessed_or_in_progress"
    if record.get("visibility") != "public":
        return False, "non_public_repository_requires_separate_handling"
    if record.get("archived") is True:
        return False, "archived_repository_requires_separate_handling"
    if not record.get("full_name") or not record.get("default_branch"):
        return False, "missing_repository_identity_or_default_branch"
    slug = record["full_name"].rsplit("/", 1)[-1]
    if not any(character.isalnum() for character in slug):
        return False, "ambiguous_repository_name_requires_manual_triage"
    if record.get("blocker"):
        return False, "recorded_blocker"
    return True, "eligible_for_content_assessment_only"


def build_plan(ledger: dict, batch_size: int, offset: int) -> dict:
    if batch_size < 1 or offset < 0:
        raise ValueError("batch_size must be positive and offset must be non-negative")
    repositories = ledger.get("repositories")
    if not isinstance(repositories, list):
        raise ValueError("adoption ledger must contain a repositories array")

    eligible_records = []
    skipped = []
    for record in repositories:
        ok, reason = eligible(record)
        if ok:
            eligible_records.append(record)
        else:
            skipped.append({"full_name": record.get("full_name"), "reason": reason})

    eligible_records.sort(key=lambda item: item["full_name"].casefold())
    selected = eligible_records[offset:offset + batch_size]
    return {
        "schema_version": "1.0.0",
        "plan_type": "read_only_portal_adoption_assessment",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_inventory_scope": ledger.get("inventory_scope", {}),
        "selection": {
            "batch_size": batch_size,
            "offset": offset,
            "eligible_total": len(eligible_records),
            "selected_count": len(selected),
            "remaining_after_batch": max(0, len(eligible_records) - offset - len(selected)),
        },
        "guardrails": {
            "repository_mutations_performed": False,
            "pull_requests_created": False,
            "merges_performed": False,
            "production_deployments_performed": False,
            "selection_is_not_publication_approval": True,
        },
        "batch": [
            {
                "sequence": offset + index + 1,
                "repository_id": record.get("repository_id"),
                "full_name": record["full_name"],
                "default_branch": record["default_branch"],
                "assessment_status": "queued_for_inspection",
                "eligibility_basis": "public, non-archived, not_assessed, identity and default branch present",
                "required_steps": ASSESSMENT_STEPS,
                "publication_approved": False,
            }
            for index, record in enumerate(selected)
        ],
        "skipped_or_out_of_scope": skipped,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", default="registry/sites/repository-portal-adoption.json")
    parser.add_argument("--batch-size", type=int, default=5)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    ledger = json.loads(Path(args.ledger).read_text(encoding="utf-8"))
    plan = build_plan(ledger, args.batch_size, args.offset)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    print(
        f"Planned {plan['selection']['selected_count']} assessments "
        f"from {plan['selection']['eligible_total']} eligible repositories; "
        f"no repositories changed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
