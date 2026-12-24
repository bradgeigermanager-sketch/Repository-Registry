#!/usr/bin/env python3
"""Reconcile immutable enrichment batches into reviewable, non-mutating proposals."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ENDPOINTS = ("metadata", "branches", "latest_commit", "open_pulls", "open_issues", "ci_runs")
FIELD_MAP = {
    "default_branch": "default_branch",
    "visibility": "visibility",
    "archived": "archived",
    "disabled": "disabled",
    "description": "description",
    "topics": "topics",
    "created_at": "created_at",
    "updated_at": "updated_at",
    "pushed_at": "pushed_at",
    "language": "primary_language",
}


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return data


def load_observations(batch_dir: Path) -> tuple[list[dict[str, Any]], list[str]]:
    observations: list[dict[str, Any]] = []
    sources: list[str] = []
    for path in sorted(batch_dir.glob("enrichment-*-batch-*.json")):
        payload = load_json(path)
        if not isinstance(payload.get("observations"), list):
            raise ValueError(f"{path}: observations must be an array")
        sources.append(path.as_posix())
        for item in payload["observations"]:
            if not isinstance(item, dict):
                raise ValueError(f"{path}: invalid observation item")
            item = dict(item)
            item["_source_batch"] = path.as_posix()
            observations.append(item)
    return observations, sources


def endpoint_latest(records: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    usable = [r for r in records if r.get("status") == "success"]
    if not usable:
        return None, []
    usable.sort(key=lambda r: parse_time(r.get("observed_at")) or datetime.min.replace(tzinfo=timezone.utc))
    newest_time = parse_time(usable[-1].get("observed_at"))
    tied = [r for r in usable if parse_time(r.get("observed_at")) == newest_time]
    signatures = {json.dumps(r.get("data"), sort_keys=True, separators=(",", ":")) for r in tied}
    return usable[-1], tied if len(signatures) > 1 else []


def reconcile(registry: dict[str, Any], observations: list[dict[str, Any]],
              source_batches: list[str], stale_after_days: int = 30,
              generated_at: str | None = None) -> dict[str, Any]:
    generated = generated_at or datetime.now(timezone.utc).isoformat()
    now_dt = parse_time(generated) or datetime.now(timezone.utc)
    repositories = registry.get("repositories", [])
    registry_by_id = {r.get("repository_id"): r for r in repositories if r.get("repository_id")}
    if len(registry_by_id) != len(repositories):
        raise ValueError("Registry repository IDs are missing or duplicated.")

    grouped: dict[str, dict[str, list[dict[str, Any]]]] = {}
    unmatched: list[dict[str, Any]] = []
    invalid: list[dict[str, Any]] = []
    for observation in observations:
        rid = observation.get("repository_id")
        if not rid or not observation.get("full_name"):
            invalid.append({"full_name": observation.get("full_name"), "reason": "missing stable repository ID or full_name"})
            continue
        if rid not in registry_by_id:
            unmatched.append({"repository_id": rid, "full_name": observation.get("full_name"),
                              "source_batch": observation.get("_source_batch"),
                              "disposition": "unmatched_identity_review_required"})
            continue
        grouped.setdefault(rid, {})
        endpoints = observation.get("endpoints")
        if not isinstance(endpoints, dict):
            invalid.append({"repository_id": rid, "reason": "endpoints must be an object"})
            continue
        for endpoint, result in endpoints.items():
            if endpoint not in ENDPOINTS or not isinstance(result, dict):
                invalid.append({"repository_id": rid, "endpoint": endpoint, "reason": "unknown endpoint or invalid result"})
                continue
            record = dict(result)
            record["_source_batch"] = observation.get("_source_batch")
            grouped[rid].setdefault(endpoint, []).append(record)

    proposals: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    unavailable: list[dict[str, Any]] = []
    stale: list[dict[str, Any]] = []
    endpoint_success: dict[str, int] = {name: 0 for name in ENDPOINTS}
    endpoint_errors: dict[str, int] = {name: 0 for name in ENDPOINTS}
    endpoint_incomplete: dict[str, int] = {name: 0 for name in ENDPOINTS}
    complete_repositories = 0
    observed_repositories = set(grouped)

    for rid, repo in registry_by_id.items():
        endpoint_records = grouped.get(rid, {})
        all_success = True
        for endpoint in ENDPOINTS:
            records = endpoint_records.get(endpoint, [])
            latest, tied_conflicts = endpoint_latest(records)
            failed_records = [r for r in records if r.get("status") != "success"]
            if failed_records:
                all_success = False
                endpoint_errors[endpoint] += 1
                unavailable.append({"repository_id": rid, "full_name": repo["full_name"],
                                    "endpoint": endpoint, "status": "partial_failure" if latest else "error",
                                    "observations": [{"observed_at": r.get("observed_at"), "error": r.get("error"),
                                                      "http_status": r.get("http_status"),
                                                      "source_batch": r.get("_source_batch")} for r in failed_records]})
            if latest is None:
                all_success = False
                continue
            data = latest.get("data")
            if isinstance(data, dict) and data.get("pagination_complete") is False:
                all_success = False
                endpoint_incomplete[endpoint] += 1
                unavailable.append({"repository_id": rid, "full_name": repo["full_name"],
                                    "endpoint": endpoint, "status": "truncated_collection",
                                    "observed_at": latest.get("observed_at"),
                                    "source_batch": latest.get("_source_batch")})
                continue
            endpoint_success[endpoint] += 1
            if tied_conflicts:
                conflicts.append({"repository_id": rid, "full_name": repo["full_name"],
                                  "endpoint": endpoint, "conflict_type": "same_timestamp_disagreement",
                                  "observations": [{"observed_at": r.get("observed_at"), "data": r.get("data"),
                                                    "source_batch": r.get("_source_batch")} for r in tied_conflicts]})
                all_success = False
                continue
            observed_at = parse_time(latest.get("observed_at"))
            if observed_at is None or now_dt - observed_at > timedelta(days=stale_after_days):
                stale.append({"repository_id": rid, "full_name": repo["full_name"],
                              "endpoint": endpoint, "observed_at": latest.get("observed_at"),
                              "reason": "missing_or_older_than_threshold"})

            if endpoint == "metadata" and isinstance(data, dict):
                for source_field, target_field in FIELD_MAP.items():
                    value = data.get(source_field)
                    if value is None:
                        continue
                    current = repo.get(target_field)
                    if value != current:
                        proposals.append({"proposal_id": f"reconcile:{rid}:{target_field}:{latest.get('observed_at')}",
                                          "repository_id": rid, "full_name": repo["full_name"],
                                          "field": target_field, "current_value": current,
                                          "observed_value": value, "observed_at": latest.get("observed_at"),
                                          "evidence_endpoint": endpoint,
                                          "source_batch": latest.get("_source_batch"),
                                          "status": "proposed_change_requires_review"})
                license_data = data.get("license")
                if isinstance(license_data, dict):
                    value = license_data.get("spdx_id") or license_data.get("key")
                    if value and value != repo.get("license"):
                        proposals.append({"proposal_id": f"reconcile:{rid}:license:{latest.get('observed_at')}",
                                          "repository_id": rid, "full_name": repo["full_name"],
                                          "field": "license", "current_value": repo.get("license"),
                                          "observed_value": value, "observed_at": latest.get("observed_at"),
                                          "evidence_endpoint": endpoint, "source_batch": latest.get("_source_batch"),
                                          "status": "proposed_change_requires_review"})
            elif endpoint == "latest_commit" and isinstance(data, dict) and data.get("sha"):
                current = repo.get("latest_inspected_commit")
                if data["sha"] != current:
                    proposals.append({"proposal_id": f"reconcile:{rid}:latest_commit:{data['sha']}",
                                      "repository_id": rid, "full_name": repo["full_name"],
                                      "field": "latest_inspected_commit", "current_value": current,
                                      "observed_value": data["sha"], "observed_at": latest.get("observed_at"),
                                      "evidence_endpoint": endpoint, "source_batch": latest.get("_source_batch"),
                                      "status": "proposed_change_requires_review"})
        if all_success and len(endpoint_records) >= len(ENDPOINTS):
            complete_repositories += 1

    # Report coverage against the entire canonical repository set, not just observed items.
    return {
        "schema_version": "1.0.0",
        "report_type": "registry_reconciliation",
        "generated_at": generated,
        "source_registry_id": registry.get("registry_id"),
        "source_batch_files": source_batches,
        "policy": {
            "canonical_registry_mutated": False,
            "matching_key": "repository_id",
            "missing_or_error_observations_are_not_deletions": True,
            "proposals_require_human_review": True,
            "stale_after_days": stale_after_days
        },
        "coverage": {
            "registry_repositories": len(repositories),
            "repositories_with_any_observation": len(observed_repositories),
            "repositories_with_all_endpoint_families_successful": complete_repositories,
            "repositories_without_observations": len(repositories) - len(observed_repositories),
            "endpoint_success_counts": endpoint_success,
            "endpoint_error_counts": endpoint_errors,
            "endpoint_incomplete_counts": endpoint_incomplete,
            "source_batch_count": len(source_batches)
        },
        "summary": {
            "proposed_field_changes": len(proposals),
            "conflicts": len(conflicts),
            "unavailable_endpoint_observations": len(unavailable),
            "stale_endpoint_observations": len(stale),
            "unmatched_repository_identities": len(unmatched),
            "invalid_observations": len(invalid)
        },
        "proposals": proposals,
        "conflicts": conflicts,
        "unavailable": unavailable,
        "stale": stale,
        "unmatched_identities": unmatched,
        "invalid_observations": invalid
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", default="registry/registry.json")
    parser.add_argument("--batch-dir", default="registry/enrichment/batches")
    parser.add_argument("--output-dir", default="registry/reconciliation/reports")
    parser.add_argument("--stale-after-days", type=int, default=30)
    args = parser.parse_args()
    if args.stale_after_days < 0:
        parser.error("--stale-after-days must be non-negative")
    registry = load_json(Path(args.registry))
    observations, sources = load_observations(Path(args.batch_dir))
    report = reconcile(registry, observations, sources, args.stale_after_days)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = Path(args.output_dir) / f"reconciliation-{stamp}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite report: {output}")
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"report_path": output.as_posix(), "summary": report["summary"],
                      "coverage": report["coverage"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
