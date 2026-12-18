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
