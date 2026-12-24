#!/usr/bin/env python3
"""Build deterministic, rebuildable indexes and Markdown reports from review bundles.

Source of truth remains the per-run JSON bundles and four append-only ledgers.
Generated indexes/reports are disposable projections and must never be edited by hand.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
REVIEW_DIR = ROOT / "registry" / "reviews"
INDEX_PATH = ROOT / "registry" / "indexes" / "review-index.json"
INDEX_SCHEMA = ROOT / "schemas" / "review-index.schema.json"
RECORD_FILES = {
    "evidence": "evidence.json",
    "findings": "findings.json",
    "coverage": "coverage.json",
    "validations": "validations.json",
    "recommendations": "recommendations.json",
}


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def load_bundle(run_dir: Path) -> dict[str, Any]:
    bundle: dict[str, Any] = {"run": read_json(run_dir / "run.json", {})}
    for key, filename in RECORD_FILES.items():
        bundle[key] = read_json(run_dir / filename, [])
    return bundle


def build_index(review_dir: Path = REVIEW_DIR) -> dict[str, Any]:
    runs = []
    for run_dir in sorted(p for p in review_dir.iterdir() if p.is_dir()) if review_dir.exists() else []:
        bundle = load_bundle(run_dir)
        run = bundle["run"]
        if not run:
            continue
        runs.append({
            "run_id": run.get("run_id", run_dir.name),
            "run_path": str(run_dir.relative_to(ROOT)) if run_dir.is_relative_to(ROOT) else run_dir.name,
            "trigger": run.get("trigger"),
            "started_at": run.get("started_at"),
            "completed_at": run.get("completed_at"),
            "overall_outcome": run.get("overall_outcome"),
            "lane_coverage": run.get("lane_coverage", []),
            "inventory_coverage": run.get("inventory_coverage", {}),
            "record_counts": {
                key: len(bundle[key]) if isinstance(bundle[key], list) else 0
                for key in RECORD_FILES
            },
            "finding_summaries": [
                {
                    "finding_id": item.get("finding_id"),
                    "workstream": item.get("workstream"),
                    "severity": item.get("severity"),
                    "disposition": item.get("disposition"),
                    "statement": item.get("statement"),
                }
                for item in bundle["findings"]
            ],
            "recommendation_summaries": [
                {
                    "recommendation_id": item.get("recommendation_id"),
                    "title": item.get("title"),
                    "status": item.get("status"),
                    "priority": item.get("priority"),
                    "target_repository_ids": item.get("target_repository_ids", []),
                }
                for item in bundle["recommendations"]
            ],
            "validation_summaries": [
                {
                    "validation_id": item.get("validation_id"),
                    "status": item.get("status"),
                    "result_summary": item.get("result_summary"),
                }
                for item in bundle["validations"]
            ],
            "blockers": run.get("blockers", []),
            "ledger_persistence": run.get("ledger_persistence", {}),
            "refs": {
                "evidence": run.get("evidence_refs", []),
                "findings": run.get("finding_refs", []),
                "recommendations": run.get("recommendation_refs", []),
                "validations": run.get("validation_refs", []),
                "changes": run.get("change_refs", []),
            },
        })
    return {
        "index_schema_version": "1.0.0",
        "projection_type": "derived_review_index",
        "source_of_truth": "registry/reviews/<run_id>/*.json and registry/logs/*.json",
        "generated_from": "local_registry_checkout",
        "run_count": len(runs),
        "runs": runs,
    }


def render_report(bundle: dict[str, Any]) -> str:
    run = bundle["run"]
    if not run:
        raise ValueError("run.json is missing or empty")
    lines = [
        f"# Coordinated Review: {run.get('run_id', 'unknown')}",
        "",
        f"- **Outcome:** {run.get('overall_outcome', 'unknown')}",
        f"- **Trigger:** {run.get('trigger', 'unknown')}",
        f"- **Started:** {run.get('started_at', 'unknown')}",
        f"- **Completed:** {run.get('completed_at') or 'not recorded'}",
        "",
        "## Workstream coverage",
        "",
        "| Lane | State | Coverage references | Summary |",
        "|---|---|---|---|",
    ]
    for lane in run.get("lane_coverage", []):
        summary = (lane.get("summary") or "").replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {lane.get('workstream', '?')} | {lane.get('coverage_state', 'unknown')} | {', '.join(lane.get('coverage_refs', []))} | {summary} |")
    inventory = run.get("inventory_coverage", {})
    lines += [
        "",
        "## Owner-wide inventory",
        "",
        f"- **Scope:** {inventory.get('scope', 'not recorded')}",
        f"- **Completeness:** {inventory.get('completeness', 'unknown')}",
        f"- **Repositories:** {inventory.get('repository_count', 'unknown')}",
        f"- **Pages attempted:** {inventory.get('pages_attempted', 'unknown')}",
        f"- **Pagination exhausted:** {inventory.get('pagination_exhausted', 'unknown')}",
    ]
    for limitation in inventory.get("limitations", []):
        lines.append(f"- **Limitation:** {limitation}")
    lines += ["", "## Findings", ""]
    for item in bundle.get("findings", []):
        lines += [
            f"### {item.get('finding_id', 'unnamed finding')} — {item.get('severity', 'unrated')}",
            "",
            item.get("statement", "(no statement)"),
            "",
            f"- Workstream: {item.get('workstream', 'unspecified')}",
            f"- Epistemic status: {item.get('epistemic_status', 'unspecified')}",
            f"- Confidence: {item.get('confidence', 'unspecified')}",
            f"- Evidence: {', '.join(item.get('evidence_refs', [])) or 'none linked'}",
            f"- Disposition: {item.get('disposition', 'unrecorded')}",
            "",
        ]
    lines += ["## Recommendations", ""]
    for item in bundle.get("recommendations", []):
        lines.append(f"- **{item.get('recommendation_id', 'unnamed')}** — {item.get('statement', item.get('title', 'No summary'))} (status: {item.get('status', 'unrecorded')})")
    lines += ["", "## Validation", ""]
    for item in bundle.get("validations", []):
        detail = item.get("result_summary") or item.get("summary") or item.get("method") or "No detail recorded"
        lines.append(f"- **{item.get('validation_id', 'unnamed')}**: {item.get('status', 'unknown')} — {detail}")
    persistence = run.get("ledger_persistence", {})
    lines += [
        "",
        "## Ledger persistence",
        "",
        f"- Readback verified: {persistence.get('readback_verified', False)}",
    ]
    for ledger in ("changelog", "recommendations", "ideas_scratchpad", "review_runs"):
        lines.append(f"- {ledger}: {persistence.get(ledger, 'not recorded')}")
    lines += ["", "## Blockers and limitations", ""]
    blockers = run.get("blockers", [])
    lines.extend([f"- {x}" for x in blockers] if blockers else ["- None recorded."])
    lines += [
        "",
        "---",
        "",
        "> This report is a generated projection of the run bundle. Verify claims against linked evidence and source revisions. A generated report does not upgrade partial coverage or pending validation to complete.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    index_parser = sub.add_parser("index", help="rebuild the derived review index")
    index_parser.add_argument("--output", type=Path, default=INDEX_PATH)
    report_parser = sub.add_parser("report", help="render one run bundle as Markdown")
    report_parser.add_argument("run_id")
    report_parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    if args.command == "index":
        result = build_index()
        schema = read_json(INDEX_SCHEMA, {})
        errors = sorted(Draft202012Validator(schema).iter_errors(result), key=lambda e: (list(map(str, e.path)), e.message))
        if errors:
            for error in errors:
                location = '/'.join(map(str, error.path))
                print('index schema: ' + location + ': ' + error.message, file=__import__('sys').stderr)
            return 1
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"indexed_runs={result['run_count']}")
        print(f"output={args.output}")
        return 0

    run_dir = REVIEW_DIR / args.run_id
    report = render_report(load_bundle(run_dir))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
        print(f"output={args.output}")
    else:
        print(report, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
