import json
from scripts.enrich_registry import endpoint_urls, summarize


def test_enrichment_endpoints_are_independent_and_scoped():
    urls = endpoint_urls("sample-owner/sample-repo")
    assert set(urls) == {"metadata", "branches", "latest_commit", "open_pulls", "open_issues", "ci_runs"}
    assert urls["branches"].endswith("/branches?per_page=100")
    assert "state=open" in urls["open_issues"]
    assert urls["ci_runs"].endswith("/actions/runs?per_page=10")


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
