#!/usr/bin/env python3
"""Create an append-only GitHub repository inventory snapshot.

Authenticated runs enumerate the selected GitHub user-repository affiliations
and follow Link-header pagination. Anonymous fallback can see only public
repositories and is always marked partial. Prior snapshots are never replaced.
"""
from __future__ import annotations
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

API = "https://api.github.com"
DEFAULT_AFFILIATIONS = ("owner", "collaborator", "organization_member")
ALLOWED_AFFILIATIONS = frozenset(DEFAULT_AFFILIATIONS)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_next_link(header: str | None) -> str | None:
    if not header:
        return None
    for part in header.split(","):
        match = re.match(r'\\s*<([^>]+)>\\s*;\\s*rel="([^"]+)"', part)
        if match and match.group(2) == "next":
            return match.group(1)
    return None


def normalize_repository(item: dict[str, Any], observed_at: str) -> dict[str, Any]:
    license_data = item.get("license") or {}
    return {
        "repository_id": f"github:{item['id']}",
        "github_repository_id": str(item["id"]),
        "owner": (item.get("owner") or {}).get("login"),
        "name": item.get("name"),
        "full_name": item.get("full_name"),
        "canonical_url": item.get("html_url"),
        "description": item.get("description"),
        "default_branch": item.get("default_branch"),
        "visibility": item.get("visibility"),
        "private": item.get("private"),
        "archived": item.get("archived"),
        "disabled": item.get("disabled"),
        "fork": item.get("fork"),
        "parent_repository_id": str((item.get("parent") or {}).get("id")) if item.get("parent") else None,
        "primary_language": item.get("language"),
        "license": license_data.get("spdx_id"),
        "topics": item.get("topics") or [],
        "created_at": item.get("created_at"),
        "updated_at": item.get("updated_at"),
        "pushed_at": item.get("pushed_at"),
        "metadata_source": "github_rest_api",
        "observed_at": observed_at,
        "metadata_completeness": "full_api_metadata",
    }


def fetch_page(url: str, token: str | None) -> tuple[list[dict[str, Any]], str | None]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "repository-registry-inventory/0.2",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, list):
            raise ValueError("Expected GitHub repository-list response to be a JSON array.")
        return payload, parse_next_link(response.headers.get("Link"))


def collect(
    owner: str,
    token: str | None,
    api_url: str = API,
    affiliations: tuple[str, ...] = DEFAULT_AFFILIATIONS,
) -> dict[str, Any]:
    observed_at = utc_now().isoformat()
    if token:
        requested_affiliations = tuple(dict.fromkeys(affiliations))
        if not requested_affiliations:
            raise ValueError("At least one repository affiliation must be requested.")
        unknown = set(requested_affiliations) - ALLOWED_AFFILIATIONS
        if unknown:
            raise ValueError(f"Unsupported affiliation(s): {', '.join(sorted(unknown))}")
        affiliation_query = ",".join(requested_affiliations)
        url = (
            f"{api_url}/user/repos?visibility=all&affiliation={affiliation_query}"
            "&sort=full_name&direction=asc&per_page=100"
        )
        source = "GitHub REST API /user/repos with visibility=all and requested affiliations"
        scope = "authenticated_user_repositories"
    else:
        # Anonymous fallback cannot enumerate private or collaborator-only access.
        url = f"{api_url}/users/{owner}/repos?type=public&sort=full_name&direction=asc&per_page=100"
        source = "GitHub REST API /users/{owner}/repos?type=public (anonymous fallback)"
        scope = "public_repositories_owned_by_owner_only"
        requested_affiliations = ()

    records: list[dict[str, Any]] = []
    pages_attempted: list[str] = []
    pages_retrieved = 0
    errors: list[str] = []
    while url:
        pages_attempted.append(url)
        try:
            batch, next_url = fetch_page(url, token)
            records.extend(normalize_repository(item, observed_at) for item in batch)
            pages_retrieved += 1
            url = next_url
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"page_{len(pages_attempted)}: {type(exc).__name__}: {exc}")
            break

    ids = [record["repository_id"] for record in records]
    names = [record["full_name"].casefold() for record in records if record["full_name"]]
    if len(ids) != len(set(ids)) or len(names) != len(set(names)):
        errors.append("Duplicate repository IDs or full names detected in the returned pages.")

    # A successful anonymous listing is still partial because its visibility
    # and access scope excludes private and collaborator-only repositories.
    completeness = "partial" if errors or not token else "complete"
    if not token:
        completeness_note = (
            "Anonymous public-owner listing only; private repositories and repositories "
            "accessible through collaborator or organization-member affiliation are outside "
            "the observable scope. This snapshot must not be treated as a complete account inventory."
        )
    elif errors:
        completeness_note = "One or more pages failed or duplicate records were detected; inventory is partial."
    else:
        completeness_note = (
            "All pages for the requested authenticated user-repository affiliations were retrieved. "
            "Completeness is limited to repositories visible to the token and the requested affiliations."
        )

    return {
        "schema_version": "1.1.0",
        "inventory_id": f"inventory:{owner}:{observed_at}",
        "observed_at": observed_at,
        "owner": owner,
        "source": source,
        "scope": scope,
        "requested_affiliations": list(requested_affiliations),
        "authenticated": bool(token),
        "pages_attempted": len(pages_attempted),
        "pages_retrieved": pages_retrieved,
        "page_size": 100,
        "returned_count": len(records),
        "completeness": completeness,
        "completeness_note": completeness_note,
        "errors": errors,
        "repositories": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", required=True)
    parser.add_argument("--output-dir", default="registry/inventory/snapshots")
    parser.add_argument(
        "--affiliations",
        default=",".join(DEFAULT_AFFILIATIONS),
        help="Comma-separated authenticated scopes: owner,collaborator,organization_member",
    )
    parser.add_argument("--api-url", default=API, help=argparse.SUPPRESS)
    args = parser.parse_args()
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print(
            "Warning: no GH_TOKEN/GITHUB_TOKEN supplied; only public owner repositories "
            "can be listed and the resulting snapshot will be partial.",
            file=sys.stderr,
        )
    affiliations = tuple(value.strip() for value in args.affiliations.split(",") if value.strip())
    snapshot = collect(args.owner, token, args.api_url.rstrip("/"), affiliations)
    timestamp = utc_now().strftime("%Y%m%dT%H%M%SZ")
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"inventory-{timestamp}.json"
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing snapshot: {output_path}")
    output_path.write_text(json.dumps(snapshot, indent=2) + "\\n", encoding="utf-8")
    print(
        f"snapshot={output_path} repositories={snapshot['returned_count']} "
        f"completeness={snapshot['completeness']} scope={snapshot['scope']}"
    )
    for error in snapshot["errors"]:
        print(f"warning={error}", file=sys.stderr)
    return 0 if snapshot["completeness"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
