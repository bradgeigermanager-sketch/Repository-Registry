import copy,json
from pathlib import Path
from scripts.build_knowledge_graph import build_graph
from scripts.validate_knowledge_graph import validate_graph
ROOT=Path(__file__).resolve().parents[1]
def build():
    registry=json.loads((ROOT/"registry/registry.json").read_text(encoding="utf-8"))
    return build_graph(registry,generated_at="2026-12-22T00:00:00Z")
def test_graph_projection_contains_typed_entities_and_edges():
    graph=build(); types={n["node_type"] for n in graph["nodes"]}
    assert {"repository","artifact","relationship","component","review_run","evidence","finding","recommendation","validation","change","idea"} <= types
    assert graph["projection_type"]=="derived_knowledge_graph"; assert validate_graph(graph)==[]
def test_candidate_relationships_are_not_promoted():
    relationships=[n for n in build()["nodes"] if n["node_type"]=="relationship"]
    assert len(relationships)==7; assert all(n["status"]=="candidate" for n in relationships)
def test_edges_preserve_provenance_and_evidence_node_types():
    graph=build(); assert graph["edges"]
    assert all(e["provenance"]["source_record_id"] and e["provenance"]["source_path"] for e in graph["edges"])
    assert all(ref.startswith("evidence:") for e in graph["edges"] for ref in e["evidence_node_ids"])
def test_validator_rejects_unresolved_endpoint():
    graph=build(); broken=copy.deepcopy(graph); broken["edges"][0]["target_node_id"]="missing:node"
    assert any("unresolved target node" in e for e in validate_graph(broken))
def test_validator_rejects_non_evidence_evidence_reference():
    graph=build(); broken=copy.deepcopy(graph); non_evidence=next(n["node_id"] for n in broken["nodes"] if n["node_type"]=="repository")
    broken["edges"][0]["evidence_node_ids"]=[non_evidence]
    assert any("not an evidence node" in e for e in validate_graph(broken))


def test_recommendation_implementation_and_run_ledger_edges_are_projected():
    graph=build()
    edge_types={edge["edge_type"] for edge in graph["edges"]}
    assert "recommendation_implemented_by_change" in edge_types
    assert "run_created_recommendation" in edge_types


def test_validator_rejects_inaccurate_summary_counts():
    graph=build()
    broken=copy.deepcopy(graph)
    broken["summary"]["nodes_repository"] += 1
    assert any("summary counts do not match" in error for error in validate_graph(broken))


def test_graph_explorer_exposes_provenance_aware_navigation_controls():
    page=(ROOT/"dashboard/graph.html").read_text(encoding="utf-8")
    for control in ("id=\"edgeType\"","id=\"epistemic\"","id=\"depth\"","id=\"direction\"","id=\"share\"","id=\"export\""):
        assert control in page
    assert "source_record_id" in page
    assert "source_path" in page
    assert "navigator.clipboard.writeText" in page
    assert "registry-focused-subgraph.json" in page


def test_graph_explorer_supports_workstream_centered_navigation():
    page=(ROOT/"dashboard/graph.html").read_text(encoding="utf-8")
    assert 'id="workstream"' in page
    assert 'id="workstreamSummary"' in page
    assert 'n.attributes.workstream===ws' in page
    assert "within two recorded relationship steps" in page
    assert 'searchParams.set("workstream",activeWorkstream)' in page
    assert 'params.get("workstream")' in page


def test_relationship_projection_preserves_evidence_and_lifecycle_metadata():
    registry=json.loads((ROOT/"registry/registry.json").read_text(encoding="utf-8"))
    relationship=registry["relationships"][0]
    relationship["confidence"]=0.72
    relationship["reuse_constraints"]=["Validate parser behavior before reuse."]
    relationship["status_history"]=[{"event_id":"evt-1","status":"candidate","changed_at":"2026-12-20T00:00:00Z","reason":"Initial evidence-linked proposal.","evidence_refs":relationship["evidence_refs"]}]
    graph=build_graph(registry,generated_at="2026-12-22T00:00:00Z")
    node=next(n for n in graph["nodes"] if n["node_id"]=="relationship:"+relationship["relationship_id"])
    assert node["attributes"]["evidence_refs"]==relationship["evidence_refs"]
    assert node["attributes"]["confidence"]==0.72
    assert node["attributes"]["reuse_constraints"]==["Validate parser behavior before reuse."]
    assert node["attributes"]["status_history"][0]["event_id"]=="evt-1"


def test_graph_explorer_exposes_relationship_catalog_and_lifecycle():
    page=(ROOT/"dashboard/graph.html").read_text(encoding="utf-8")
    for marker in ('id="relationshipSearch"','id="relationshipStatus"','id="relationshipType"','id="relationshipList"','id="relationshipHistory"'):
        assert marker in page
    assert "Workstream scope not recorded" in page
    assert "No status history is recorded" in page
    assert "evidence_refs" in page
    assert "Candidate links are proposals" in page


def test_graph_explorer_exposes_component_reuse_and_overlap_views():
    page=(ROOT/"dashboard/graph.html").read_text(encoding="utf-8")
    assert 'id="componentStats"' in page
    assert 'id="componentList"' in page
    assert 'id="componentOverlap"' in page
    assert 'id="componentDetail"' in page
    assert "candidate_target_repository" in page
    assert "not proof of duplicated functionality" in page
