#!/usr/bin/env python3
"""Validate structured review evidence artifacts and cross-record references."""
from __future__ import annotations
import json
import sys
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schemas"
REVIEW_DIR = ROOT / "registry" / "reviews"

SCHEMAS = {
    "run": ("run", "review-run.schema.json"),
    "evidence": ("evidence", "review-evidence.schema.json"),
    "findings": ("finding", "review-finding.schema.json"),
    "coverage": ("coverage", "review-coverage.schema.json"),
    "validations": ("validation", "review-validation.schema.json"),
    "recommendations": ("recommendation", "recommendation-evidence.schema.json"),
}

def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))

def validate(data, schema_path: Path, label: str) -> list[str]:
    schema = load(schema_path)
    errors = sorted(Draft202012Validator(schema).iter_errors(data),
                    key=lambda e: (list(map(str, e.path)), e.message))
    return [f"{label}: {'/'.join(map(str, e.path))}: {e.message}" for e in errors]

def validate_bundle(bundle: dict, label: str = "bundle") -> list[str]:
    errors: list[str] = []
    for bundle_key, (record_label, schema_name) in SCHEMAS.items():
        if bundle_key not in bundle:
            continue
        value = bundle[bundle_key]
        values = value if isinstance(value, list) else [value]
        for index, item in enumerate(values):
            errors.extend(validate(item, SCHEMA_DIR / schema_name, f"{label}.{record_label}[{index}]"))
    evidence = bundle.get("evidence", [])
    findings = bundle.get("findings", [])
    validations = bundle.get("validations", [])
    recommendations = bundle.get("recommendations", [])
    evidence_ids = {x.get("evidence_id") for x in evidence}
    finding_ids = {x.get("finding_id") for x in findings}
    validation_ids = {x.get("validation_id") for x in validations}
    recommendation_ids = {x.get("recommendation_id") for x in recommendations}
    coverage_records = bundle.get("coverage", [])
    coverage_ids = {x.get("coverage_id") for x in coverage_records}
    run = bundle.get("run")
    record_groups = [
        ("evidence", evidence, "evidence_id"),
        ("findings", findings, "finding_id"),
        ("coverage", coverage_records, "coverage_id"),
        ("validations", validations, "validation_id"),
        ("recommendations", recommendations, "recommendation_id"),
    ]
    for group_name, records, id_field in record_groups:
        identifiers = [item.get(id_field) for item in records]
        if len(identifiers) != len(set(identifiers)):
            errors.append(f"{label}: duplicate {group_name} identifiers")
        if run:
            for item in records:
                if item.get("run_id") != run.get("run_id"):
                    errors.append(f"{label}: {group_name} record {item.get(id_field)} has mismatched run_id")
    for finding in findings:
        for ref in finding.get("evidence_refs", []):
            if ref not in evidence_ids:
                errors.append(f"{label}: finding {finding.get('finding_id')} references missing evidence {ref}")
    for validation in validations:
        for ref in validation.get("evidence_refs", []):
            if ref not in evidence_ids:
                errors.append(f"{label}: validation {validation.get('validation_id')} references missing evidence {ref}")
    for recommendation in recommendations:
        for ref in recommendation.get("evidence_refs", []):
            if ref not in evidence_ids:
                errors.append(f"{label}: recommendation {recommendation.get('recommendation_id')} references missing evidence {ref}")
    if run:
        for field, known in (("evidence_refs", evidence_ids), ("finding_refs", finding_ids),
                             ("validation_refs", validation_ids), ("recommendation_refs", recommendation_ids)):
            for ref in run.get(field, []):
                if ref not in known:
                    errors.append(f"{label}: run references missing {field} item {ref}")
        lane_items = run.get("lane_coverage", [])
        lanes = {item.get("workstream") for item in lane_items}
        missing = set("ABCDEFG") - lanes
        if missing:
            errors.append(f"{label}: run missing workstream coverage {sorted(missing)}")
        if len(lane_items) != 7 or len(lanes) != 7:
            errors.append(f"{label}: run must contain exactly one coverage declaration for each A-G workstream")
        for lane in lane_items:
            for ref in lane.get("coverage_refs", []):
                if ref not in coverage_ids:
                    errors.append(f"{label}: lane {lane.get('workstream')} references missing coverage {ref}")
        if run.get("overall_outcome") == "complete":
            if run.get("inventory_coverage", {}).get("completeness") != "complete":
                errors.append(f"{label}: complete run has incomplete inventory coverage")
            persistence = run.get("ledger_persistence", {})
            expected = ("changelog", "recommendations", "ideas_scratchpad", "review_runs")
            if not persistence.get("readback_verified") or any(persistence.get(k) != "persisted_verified" for k in expected):
                errors.append(f"{label}: complete run lacks verified persistence of all four ledgers")
            if any(item.get("coverage_state") in ("blocked", "inaccessible", "not_attempted", "partially_inspected", "inventory_only")
                   for item in run.get("lane_coverage", [])):
                errors.append(f"{label}: complete run contains incomplete lane coverage")
    return errors

def main() -> int:
    if not REVIEW_DIR.exists():
        print("review-evidence: no registry/reviews directory")
        return 0
    errors: list[str] = []
    for run_dir in sorted(p for p in REVIEW_DIR.iterdir() if p.is_dir()):
        bundle = {}
        for key, filename in (("run", "run.json"), ("evidence", "evidence.json"),
                              ("findings", "findings.json"), ("coverage", "coverage.json"),
                              ("validations", "validations.json"), ("recommendations", "recommendations.json")):
            path = run_dir / filename
            if path.exists():
                bundle[key] = load(path)
        errors.extend(validate_bundle(bundle, run_dir.name))
    for error in errors:
        print(error)
    print(f"review_bundles={len(list(p for p in REVIEW_DIR.iterdir() if p.is_dir()))}")
    print("review_evidence_validation=PASS" if not errors else "review_evidence_validation=FAIL")
    return 0 if not errors else 1

if __name__ == "__main__":
    sys.exit(main())
