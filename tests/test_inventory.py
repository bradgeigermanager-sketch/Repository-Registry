from scripts import inventory_github
from scripts.inventory_github import normalize_repository, parse_next_link


def test_parse_next_link():
    header = '<https://api.github.com/user/repos?page=2>; rel="next", <https://api.github.com/user/repos?page=5>; rel="last"'
    assert parse_next_link(header) == "https://api.github.com/user/repos?page=2"


def test_parse_missing_next_link():
    assert parse_next_link(None) is None
    assert parse_next_link('<https://api.github.com/x?page=1>; rel="first"') is None


def test_normalize_repository_preserves_stable_identity_and_unknowns():
    record = normalize_repository({
        "id": 42, "name": "Example", "full_name": "owner/Example",
        "html_url": "https://github.com/owner/Example", "owner": {"login": "owner"},
        "license": {"spdx_id": "MIT"}, "topics": ["schema"]
    }, "2026-12-18T00:00:00+00:00")
    assert record["repository_id"] == "github:42"
    assert record["full_name"] == "owner/Example"
    assert record["default_branch"] is None
    assert record["license"] == "MIT"


def _repo(repo_id, name):
    return {
        "id": repo_id,
        "name": name,
        "full_name": f"owner/{name}",
        "html_url": f"https://github.com/owner/{name}",
        "owner": {"login": "owner"},
    }


def test_authenticated_inventory_requests_all_affiliations_and_follows_pages(monkeypatch):
    calls = []

    def fake_fetch_page(url, token):
        calls.append((url, token))
        if "page=2" in url:
            return [_repo(2, "collaborator-repo")], None
        return [_repo(1, "owned-repo")], "https://api.github.com/user/repos?page=2"

    monkeypatch.setattr(inventory_github, "fetch_page", fake_fetch_page)
    result = inventory_github.collect("owner", "test-token")

    assert "affiliation=owner,collaborator,organization_member" in calls[0][0]
    assert all(token == "test-token" for _, token in calls)
    assert result["requested_affiliations"] == ["owner", "collaborator", "organization_member"]
    assert result["scope"] == "authenticated_user_repositories"
    assert result["pages_attempted"] == result["pages_retrieved"] == 2
    assert result["returned_count"] == 2
    assert result["completeness"] == "complete"


def test_anonymous_inventory_is_partial_even_when_public_pagination_succeeds(monkeypatch):
    monkeypatch.setattr(
        inventory_github,
        "fetch_page",
        lambda url, token: ([_repo(1, "public-repo")], None),
    )
    result = inventory_github.collect("owner", None)

    assert result["scope"] == "public_repositories_owned_by_owner_only"
    assert result["completeness"] == "partial"
    assert "private repositories" in result["completeness_note"]
    assert result["requested_affiliations"] == []


def test_collect_rejects_unknown_affiliation():
    import pytest

    with pytest.raises(ValueError, match="Unsupported affiliation"):
        inventory_github.collect("owner", "token", affiliations=("owner", "unknown"))
