import io
import json
import pytest
from urllib.parse import parse_qs, urlsplit
from scripts.enrich_registry import (endpoint_urls, observation_is_complete,
                                     request_collection, summarize)


def test_enrichment_endpoints_are_independent_and_scoped():
    urls = endpoint_urls("sample-owner/sample-repo")
    assert set(urls) == {"metadata", "branches", "latest_commit", "open_pulls", "open_issues", "ci_runs"}
    assert urls["branches"].endswith("/branches")
    assert "state=open" in urls["open_issues"]
    assert urls["ci_runs"].endswith("/actions/runs")


def test_issue_enrichment_excludes_pull_requests():
    result = summarize("open_issues", [
        {"number": 2, "title": "Issue", "state": "open", "html_url": "https://example.test/2"},
        {"number": 3, "title": "PR", "state": "open", "pull_request": {"url": "api"}},
    ])
    assert result["data"]["count_returned"] == 1
    assert result["data"]["items"][0]["number"] == 2


def test_branch_summary_marks_possible_truncation():
    full_page = [{"name": f"branch-{i}"} for i in range(100)]
    result = summarize("branches", full_page)
    assert result["data"]["count_returned"] == 100
    assert result["data"]["pagination_complete"] is False


def test_ci_summary_preserves_run_state_and_commit_identity():
    result = summarize("ci_runs", {"total_count": 1, "workflow_runs": [
        {"id": 7, "name": "CI", "status": "completed", "conclusion": "success",
         "head_sha": "abc123", "html_url": "https://example.test/run"}
    ]})
    run = result["data"]["runs"][0]
    assert run["head_sha"] == "abc123"
    assert run["conclusion"] == "success"



def test_collection_fetch_follows_pages_until_short_page():
    calls = []

    def opener(request, timeout=30):
        page = int(parse_qs(urlsplit(request.full_url).query)["page"][0])
        calls.append(page)
        rows = [{"name": f"branch-{i}"} for i in range(100 if page == 1 else 3)]
        return io.BytesIO(json.dumps(rows).encode("utf-8"))

    items, pages, complete = request_collection(
        "https://api.github.com/repos/o/r/branches", "token", opener
    )
    assert len(items) == 103
    assert pages == 2
    assert complete is True
    assert calls == [1, 2]


def test_collection_fetch_marks_safety_cap_truncation():
    def opener(request, timeout=30):
        return io.BytesIO(json.dumps([{"name": "branch"}] * 100).encode("utf-8"))

    items, pages, complete = request_collection(
        "https://api.github.com/repos/o/r/branches", "token", opener,
        page_size=100, max_pages=2
    )
    assert len(items) == 200
    assert pages == 2
    assert complete is False


def test_ci_summary_uses_collection_page_size():
    result = summarize("ci_runs", {"total_count": 100, "workflow_runs": [
        {"id": i, "name": "CI", "status": "completed", "conclusion": "success"}
        for i in range(100)
    ]})
    assert result["data"]["page_size"] == 100
    assert result["data"]["pagination_complete"] is False



def test_truncated_endpoint_keeps_repository_out_of_checkpoint():
    observation = {
        "repository_id": "github:1",
        "endpoints": {
            name: {"status": "success", "data": {"pagination_complete": True}}
            for name in ("metadata", "branches", "latest_commit", "open_pulls", "open_issues", "ci_runs")
        }
    }
    observation["endpoints"]["branches"]["data"]["pagination_complete"] = False
    assert observation_is_complete(observation) is False


def test_missing_endpoint_keeps_repository_out_of_checkpoint():
    observation = {
        "repository_id": "github:1",
        "endpoints": {
            name: {"status": "success"}
            for name in ("metadata", "branches", "latest_commit", "open_pulls", "open_issues")
        }
    }
    assert observation_is_complete(observation) is False


def test_fully_successful_untruncated_observation_can_advance_checkpoint():
    observation = {
        "repository_id": "github:1",
        "endpoints": {
            name: {"status": "success", "data": {"pagination_complete": True}}
            for name in ("metadata", "branches", "latest_commit", "open_pulls", "open_issues", "ci_runs")
        }
    }
    assert observation_is_complete(observation) is True



def test_workflow_collection_rejects_malformed_object_response():
    def opener(request, timeout=30):
        return io.BytesIO(json.dumps({"total_count": 0}).encode("utf-8"))

    with pytest.raises(ValueError, match="missing workflow_runs"):
        request_collection("https://api.github.com/repos/o/r/actions/runs", "token", opener)
