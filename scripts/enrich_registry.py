#!/usr/bin/env python3
"""Collect resumable, append-only GitHub repository enrichment observations.

The input registry is read-only. Each batch writes an immutable JSON observation
file and a replaceable checkpoint. API failures are recorded per endpoint and
never interpreted as empty repository data.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

API = "https://api.github.com"
ENDPOINTS = ("metadata", "branches", "latest_commit", "open_pulls", "open_issues", "ci_runs")


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def request_json(url: str, token: str, opener=urllib.request.urlopen,
                 retries: int = 3) -> Any:
    """GET JSON with bounded retries for transient failures."""
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "repository-registry-enrichment/1.1",
    }
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=headers)
        try:
            with opener(req, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            retryable = exc.code in (500, 502, 503, 504, 429)
            if exc.code == 403 and exc.headers.get("X-RateLimit-Remaining") == "0":
                retryable = True
            if not retryable or attempt >= retries:
                raise
            retry_after = exc.headers.get("Retry-After")
            delay = min(float(retry_after), 60.0) if retry_after else min(2 ** attempt, 20)
        except (urllib.error.URLError, TimeoutError):
            if attempt >= retries:
                raise
            delay = min(2 ** attempt, 20)
        time.sleep(delay + random.uniform(0, 0.25))


def request_collection(url: str, token: str, opener=urllib.request.urlopen,
                       page_size: int = 100, max_pages: int = 20) -> tuple[list[Any], int, bool]:
    """Fetch numbered pages until a short page; flag safety-cap truncation."""
    parsed = urllib.parse.urlsplit(url)
    query = urllib.parse.parse_qs(parsed.query)
    query["per_page"] = [str(page_size)]
    items: list[Any] = []
    for page in range(1, max_pages + 1):
        query["page"] = [str(page)]
        page_url = urllib.parse.urlunsplit(
            (parsed.scheme, parsed.netloc, parsed.path,
             urllib.parse.urlencode(query, doseq=True), parsed.fragment)
        )
        payload = request_json(page_url, token, opener)
        if isinstance(payload, dict):
            if "workflow_runs" not in payload:
                raise ValueError("Workflow-run response is missing workflow_runs.")
            rows = payload["workflow_runs"]
        else:
            rows = payload
        if not isinstance(rows, list):
            raise ValueError("Expected a list response from collection endpoint.")
        items.extend(rows)
        if len(rows) < page_size:
            return items, page, True
    return items, max_pages, False


def endpoint_urls(full_name: str) -> dict[str, str]:
    quoted = urllib.parse.quote(full_name, safe="/")
    base = f"{API}/repos/{quoted}"
    return {
        "metadata": base,
        "branches": base + "/branches",
        "latest_commit": base + "/commits?per_page=1",
        "open_pulls": base + "/pulls?state=open",
        "open_issues": base + "/issues?state=open",
        "ci_runs": base + "/actions/runs",
    }


def summarize(endpoint: str, payload: Any) -> dict[str, Any]:
    observed = now()
    if endpoint == "metadata":
        keys = ("id", "full_name", "description", "default_branch", "visibility",
                "private", "archived", "disabled", "language", "license",
                "topics", "created_at", "updated_at", "pushed_at", "size")
        return {"observed_at": observed, "status": "success",
                "data": {k: payload.get(k) for k in keys}}
    if endpoint == "branches":
        return {"observed_at": observed, "status": "success",
                "data": {"count_returned": len(payload),
                         "names": [x.get("name") for x in payload],
                         "page_size": 100, "pagination_complete": len(payload) < 100}}
    if endpoint == "latest_commit":
        item = payload[0] if payload else None
        commit = (item or {}).get("commit") or {}
        return {"observed_at": observed, "status": "success",
                "data": None if item is None else {
                    "sha": item.get("sha"), "url": item.get("html_url"),
                    "message": ((commit.get("message") or "").splitlines() or [""])[0],
                    "date": ((commit.get("committer") or {}).get("date"))}}
    if endpoint in ("open_pulls", "open_issues"):
        rows = [x for x in payload if endpoint != "open_issues" or "pull_request" not in x]
        return {"observed_at": observed, "status": "success",
                "data": {"count_returned": len(rows),
                         "items": [{"number": x.get("number"), "title": x.get("title"),
                                    "state": x.get("state"), "url": x.get("html_url"),
                                    "updated_at": x.get("updated_at")} for x in rows],
                         "page_size": 100, "pagination_complete": len(payload) < 100}}
    if endpoint == "ci_runs":
        runs = payload.get("workflow_runs", [])
        return {"observed_at": observed, "status": "success",
                "data": {"count_returned": len(runs),
                         "runs": [{"id": x.get("id"), "name": x.get("name"),
                                   "status": x.get("status"), "conclusion": x.get("conclusion"),
                                   "head_sha": x.get("head_sha"), "updated_at": x.get("updated_at"),
                                   "url": x.get("html_url")} for x in runs],
                         "page_size": 100, "pagination_complete": len(runs) < 100}}
    raise ValueError(f"Unknown endpoint: {endpoint}")


def observe_repository(repo: dict[str, Any], token: str, opener=urllib.request.urlopen,
                       pause: float = 0.0) -> dict[str, Any]:
    full_name = repo.get("full_name")
    if not full_name:
        raise ValueError("Registry repository record is missing full_name.")
    results: dict[str, Any] = {}
    if not repo.get("repository_id"):
        raise ValueError(f"Repository {full_name} is missing a stable repository_id.")
    for endpoint, url in endpoint_urls(full_name).items():
        try:
            if endpoint in ("branches", "open_pulls", "open_issues", "ci_runs"):
                payload, pages, complete = request_collection(url, token, opener)
                normalized = ({"workflow_runs": payload}
                              if endpoint == "ci_runs" else payload)
                summary = summarize(endpoint, normalized)
                summary["data"]["pages_fetched"] = pages
                summary["data"]["pagination_complete"] = complete
                results[endpoint] = summary
            else:
                payload = request_json(url, token, opener)
                results[endpoint] = summarize(endpoint, payload)
        except urllib.error.HTTPError as exc:
            results[endpoint] = {"observed_at": now(), "status": "error",
                                 "http_status": exc.code, "error": str(exc)}
            if exc.code in (403, 429):
                results[endpoint]["rate_limited_or_forbidden"] = True
        except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
            results[endpoint] = {"observed_at": now(), "status": "error",
                                 "error_type": type(exc).__name__, "error": str(exc)}
        if pause:
            time.sleep(pause)
    return {"repository_id": repo.get("repository_id"), "full_name": full_name,
            "observed_at": now(), "endpoints": results}


def observation_is_complete(observation: dict[str, Any]) -> bool:
    endpoints = observation.get("endpoints")
    if not isinstance(endpoints, dict) or set(endpoints) != set(ENDPOINTS):
        return False
    for result in endpoints.values():
        if not isinstance(result, dict) or result.get("status") != "success":
            return False
        data = result.get("data")
        if isinstance(data, dict) and data.get("pagination_complete") is False:
            return False
    return True


def load_checkpoint(path: Path) -> set[str]:
    if not path.exists():
        return set()
    data = json.loads(path.read_text(encoding="utf-8"))
    return set(data.get("completed_repository_ids", []))


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def run(registry_path: Path, output_dir: Path, checkpoint_path: Path, token: str,
        batch_size: int = 10, limit: int | None = None, pause: float = 0.0,
        opener=urllib.request.urlopen) -> dict[str, Any]:
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    repositories = sorted(registry["repositories"], key=lambda x: x["full_name"].casefold())
    completed = load_checkpoint(checkpoint_path)
    initial_completed_count = len(completed)
    pending = [r for r in repositories if r.get("repository_id") not in completed]
    if limit is not None:
        pending = pending[:limit]
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    batches_written = 0
    for offset in range(0, len(pending), batch_size):
        batch = pending[offset:offset + batch_size]
        observations = [observe_repository(r, token, opener, pause) for r in batch]
        payload = {"schema_version": "1.0.0", "run_id": run_id,
                   "observed_at": now(), "source_registry": str(registry_path),
                   "batch_number": batches_written + 1, "batch_size": batch_size,
                   "requested_count": len(batch), "observations": observations}
        out = output_dir / f"enrichment-{run_id}-batch-{batches_written + 1:04d}.json"
        if out.exists():
            raise FileExistsError(f"Refusing to overwrite observation batch: {out}")
        atomic_json(out, payload)
        # Only fully successful repository observations advance the checkpoint.
        # Partial failures remain eligible for retry on a later invocation.
        completed.update(
            x["repository_id"] for x in observations
            if x.get("repository_id") is not None and observation_is_complete(x)
        )
        atomic_json(checkpoint_path, {"schema_version": "1.0.0", "run_id": run_id,
                    "updated_at": now(), "completed_repository_ids": sorted(completed),
                    "source_registry": str(registry_path),
                    "note": "Checkpoint is resumable operational state; batch observations are immutable."})
        batches_written += 1
    return {"run_id": run_id, "registry_count": len(repositories),
            "already_completed": initial_completed_count,
            "newly_processed": len(completed) - initial_completed_count,
            "batches_written": batches_written, "checkpoint_count": len(completed)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", default="registry/registry.json")
    parser.add_argument("--output-dir", default="registry/enrichment/batches")
    parser.add_argument("--checkpoint", default="registry/enrichment/checkpoint.json")
    parser.add_argument("--batch-size", type=int, default=10)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--pause", type=float, default=0.15)
    args = parser.parse_args()
    if args.batch_size < 1 or args.pause < 0:
        parser.error("--batch-size must be positive and --pause non-negative")
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        parser.error("GH_TOKEN or GITHUB_TOKEN is required for enrichment.")
    result = run(Path(args.registry), Path(args.output_dir), Path(args.checkpoint),
                 token, args.batch_size, args.limit, args.pause)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
