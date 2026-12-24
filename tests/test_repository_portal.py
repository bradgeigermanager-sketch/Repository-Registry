import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = ROOT / "scripts" / "build_repository_portal.py"


def test_portal_generator_builds_source_linked_browseable_site(tmp_path):
    source = tmp_path / "sample-repo"
    output = tmp_path / "generated-site"
    (source / "docs" / "procedures").mkdir(parents=True)
    (source / "README.md").write_text("# Sample\n\nWelcome **reader**.\n", encoding="utf-8")
    (source / "docs" / "procedures" / "deploy.md").write_text(
        "# Deployment\n\n1. Validate.\n2. Publish.\n", encoding="utf-8"
    )
    (source / "src").mkdir()
    (source / "src" / "example.py").write_text("print('not executed')\n", encoding="utf-8")
    (source / ".repository-portal.yml").write_text(
        "version: 1\nrepository: owner/sample-repo\n"
        "title: Sample Portal\ntitles:\n  README.md: Project Introduction\nstart_here:\n  - README.md\n"
        "overrides:\n  \"docs/procedures/**\":\n"
        "    category: procedure\n    tags: [operations]\n"
        "exclude:\n  - \"private/**\"\n", encoding="utf-8"
    )
    (source / "private").mkdir()
    (source / "private" / "internal.md").write_text("not public", encoding="utf-8")

    subprocess.run(
        [sys.executable, str(GENERATOR), "--source", str(source), "--output", str(output)],
        check=True,
    )

    manifest = json.loads((output / "repository-portal-manifest.json").read_text(encoding="utf-8"))
    assert manifest["included_count"] == 3
    assert manifest["commit"] is None
    readme_record = next(x for x in manifest["files"] if x["path"] == "README.md")
    assert readme_record["title"] == "Project Introduction"
    readme_record = next(x for x in manifest["files"] if x["path"] == "README.md")
    assert readme_record["title"] == "Project Introduction"
    assert any(x["path"] == "private/internal.md" for x in manifest["exclusions"])
    procedure = next(x for x in manifest["files"] if x["path"].endswith("deploy.md"))
    assert procedure["category"] == "procedure"
    assert procedure["classification_basis"] == "explicit_override"
    rendered = (output / procedure["portal_path"]).read_text(encoding="utf-8")
    assert "href=\"../../../assets/portal.css\"" in rendered
    assert "View original source at commit unknown" in rendered
    assert "Deployment" in rendered
    assert (output / "browse" / "catalogue.json").exists()
    assert (output / "assets" / "portal.js").exists()


def test_portal_markdown_sanitizes_active_html():
    sys.path.insert(0, str(ROOT))
    from scripts.build_repository_portal import markdown_html

    rendered = markdown_html("# Safe\n\n<script>alert(1)</script>\n\n**bold**")
    assert "<h1" in rendered and ">Safe</h1>" in rendered
    assert "<strong>bold</strong>" in rendered
    assert "<script>" not in rendered


def test_owner_wide_portal_adoption_ledger_matches_inventory():
    from jsonschema import Draft202012Validator

    ledger = json.loads((ROOT / "registry/sites/repository-portal-adoption.json").read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "schemas/repository-portal-adoption.schema.json").read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(schema).iter_errors(ledger))
    assert not errors
    assert ledger["inventory_scope"]["repository_count"] == 195
    assert len(ledger["repositories"]) == 195
    assert ledger["counts"]["not_assessed"] == 193
    assert ledger["counts"]["preview_validated"] == 2
    assert sum(item["status"] == "not_assessed" for item in ledger["repositories"]) == 193
    assert sum(item["status"] == "preview_validated" for item in ledger["repositories"]) == 2
    assert all(item["public_deployment_approved"] is False for item in ledger["repositories"])
    state_machine = next(item for item in ledger["repositories"] if item["full_name"] == "bradgeigermanager-sketch/State-Machine-and-Heuristics-Rules-Engine")
    assert state_machine["status"] == "preview_validated"
    assert state_machine["evidence"][1]["status"] == "success"
    memory_city = next(item for item in ledger["repositories"] if item["full_name"] == "bradgeigermanager-sketch/Memory-City")
    assert memory_city["status"] == "preview_validated"
    assert memory_city["evidence"][1]["included_files"] == 104


def test_local_markdown_links_and_images_are_pinned_to_source_commit(tmp_path):
    from scripts.build_repository_portal import rewrite_local_references

    (tmp_path / "docs").mkdir()
    (tmp_path / "assets").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide", encoding="utf-8")
    (tmp_path / "assets" / "diagram.svg").write_text("<svg></svg>", encoding="utf-8")
    source_html = (
        '<p><a href="../docs/guide.md#install">Guide</a></p>'
        '<img src="../assets/diagram.svg?raw=1" alt="Diagram">'
        '<a href="https://example.com/docs">External</a>'
        '<a href="#local">Local anchor</a>'
        '<a href="../../outside.md">Traversal</a>'
        '<a href="../missing.md">Missing</a>'
    )
    rendered = rewrite_local_references(
        source_html, tmp_path, "docs/README.md",
        "https://github.com/owner/repository", "abc123def456"
    )
    assert 'href="https://github.com/owner/repository/blob/abc123def456/docs/guide.md#install"' in rendered
    assert 'src="https://raw.githubusercontent.com/owner/repository/abc123def456/assets/diagram.svg?raw=1"' in rendered
    assert 'href="https://example.com/docs"' in rendered
    assert 'href="#local"' in rendered
    assert 'href="../../outside.md"' in rendered
    assert 'href="../missing.md"' in rendered


def test_adoption_planner_selects_bounded_reviewable_batch():
    from scripts.plan_repository_portal_adoption import build_plan

    ledger = {
        "inventory_scope": {"repository_count": 4},
        "repositories": [
            {"repository_id": "3", "full_name": "owner/c", "default_branch": "main",
             "visibility": "public", "archived": False, "status": "not_assessed"},
            {"repository_id": "1", "full_name": "owner/a", "default_branch": "main",
             "visibility": "public", "archived": False, "status": "not_assessed"},
            {"repository_id": "2", "full_name": "owner/b", "default_branch": "main",
             "visibility": "private", "archived": False, "status": "not_assessed"},
            {"repository_id": "4", "full_name": "owner/d", "default_branch": "main",
             "visibility": "public", "archived": True, "status": "not_assessed"},
            {"repository_id": "5", "full_name": "owner/-", "default_branch": "main",
             "visibility": "public", "archived": False, "status": "not_assessed"},
        ],
    }
    plan = build_plan(ledger, batch_size=1, offset=1)
    assert plan["selection"]["eligible_total"] == 2
    assert plan["selection"]["selected_count"] == 1
    assert plan["batch"][0]["full_name"] == "owner/c"
    assert plan["batch"][0]["publication_approved"] is False
    assert plan["guardrails"]["repository_mutations_performed"] is False
    assert plan["guardrails"]["merges_performed"] is False
    assert len(plan["skipped_or_out_of_scope"]) == 3
    assert any(item["reason"] == "ambiguous_repository_name_requires_manual_triage"
               for item in plan["skipped_or_out_of_scope"])


def test_adoption_planner_rejects_invalid_batch_parameters():
    from scripts.plan_repository_portal_adoption import build_plan
    import pytest

    with pytest.raises(ValueError):
        build_plan({"repositories": []}, batch_size=0, offset=0)
    with pytest.raises(ValueError):
        build_plan({"repositories": []}, batch_size=5, offset=-1)
