#!/usr/bin/env python3
"""Build a traceable, derived knowledge graph from Registry source records."""
from __future__ import annotations
import argparse, json, os
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REGISTRY=ROOT/"registry"/"registry.json"
REVIEWS=ROOT/"registry"/"reviews"
LOGS=ROOT/"registry"/"logs"

def load(path): return json.loads(path.read_text(encoding="utf-8"))
def nid(kind,raw): return f"{kind}:{raw}"
def edge_id(source,relation,target,record):
    raw="|".join((source,relation,target,record)).encode("utf-8")
    value=14695981039346656037
    for byte in raw:
        value ^= byte
        value = (value * 1099511628211) & ((1 << 64) - 1)
    return f"edge:{value:016x}"

def build_graph(registry,review_dir=None,logs_dir=None,generated_at=None,source_revision=None):
    review_dir=Path(review_dir or REVIEWS); logs_dir=Path(logs_dir or LOGS)
    nodes,edges={},{}
    def add_node(kind,raw_id,label,attributes=None,status=None,source_refs=None):
        if raw_id is None: return None
        key=nid(kind,str(raw_id))
        if key not in nodes:
            nodes[key]={"node_id":key,"node_type":kind,"label":str(label or raw_id),
              "status":status,"attributes":attributes or {},"source_refs":sorted(set(x for x in (source_refs or []) if x))}
        else:
            existing=nodes[key]
            existing["source_refs"]=sorted(set(existing["source_refs"]) | set(x for x in (source_refs or []) if x))
            if existing.get("status") is None and status is not None: existing["status"]=status
            for name,value in (attributes or {}).items():
                if name not in existing["attributes"] or existing["attributes"][name] is None:
                    existing["attributes"][name]=value
        return key
    def add_edge(source,relation,target,record_id,path,evidence=(),status=None,epistemic="observed",revision=None):
        if not source or not target or source not in nodes or target not in nodes: return
        ev=sorted({x for x in evidence if x in nodes and nodes[x]["node_type"]=="evidence"})
        key=edge_id(source,relation,target,str(record_id))
        edges.setdefault(key,{"edge_id":key,"source_node_id":source,"target_node_id":target,"edge_type":relation,
          "status":status,"evidence_node_ids":ev,"provenance":{"source_record_id":str(record_id),"source_path":str(path),
          "source_revision":revision,"epistemic_status":epistemic}})
    repo_lookup={r["repository_id"]:r for r in registry.get("repositories",[])}
    repo_nodes={}
    for r in repo_lookup.values():
        raw=r["repository_id"]; repo_nodes[raw]=add_node("repository",raw,r.get("full_name") or raw,
          {k:r.get(k) for k in ("owner","name","full_name","canonical_url","description","purpose","default_branch","visibility","archived","primary_language","license","topics","domains","technologies","metadata_completeness","review_status","latest_inspected_commit")},
          r.get("review_status"),[r.get("canonical_url")])
    artifact_lookup={a["artifact_id"]:a for a in registry.get("artifacts",[])}
    artifact_nodes={}
    for a in artifact_lookup.values():
        raw=a["artifact_id"]; artifact_nodes[raw]=add_node("artifact",raw,a.get("title") or a.get("path") or raw,
          {k:a.get(k) for k in ("repository_id","path","blob_sha","format","title","description","source_ref","review_status","inventory_status","observed_at")},
          a.get("review_status"),[a.get("path")])
        add_edge(repo_nodes.get(a.get("repository_id")),"owns_artifact",artifact_nodes[raw],raw,"registry/registry.json#/artifacts",revision=a.get("blob_sha"))
    for r in registry.get("relationships",[]):
        raw=r["relationship_id"]; key=add_node("relationship",raw,raw,
          {k:r.get(k) for k in ("relationship_type","from_repository_id","to_repository_id","rationale","confidence","reuse_constraints","source_revision","target_revision","evidence_refs","source_artifact_ids","target_artifact_ids","created_at","updated_at","validation","status_history","supersedes_relationship_id","duplicate_of_relationship_id","source_workstream","target_workstream") if k in r},
          r.get("status"),["registry/registry.json#/relationships"])
        add_edge(key,"relationship_source_repository",repo_nodes.get(r.get("from_repository_id")),raw,"registry/registry.json#/relationships",status=r.get("status"),epistemic="source_claim")
        add_edge(key,"relationship_target_repository",repo_nodes.get(r.get("to_repository_id")),raw,"registry/registry.json#/relationships",status=r.get("status"),epistemic="source_claim")
        for aid in r.get("evidence_refs",[]): add_edge(key,"supported_by_artifact",artifact_nodes.get(aid),raw,"registry/registry.json#/relationships",status=r.get("status"),epistemic="source_claim")
        for aid in r.get("source_artifact_ids",[]): add_edge(key,"references_source_artifact",artifact_nodes.get(aid),raw,"registry/registry.json#/relationships",status=r.get("status"))
        for aid in r.get("target_artifact_ids",[]): add_edge(key,"references_target_artifact",artifact_nodes.get(aid),raw,"registry/registry.json#/relationships",status=r.get("status"))
    for c in registry.get("components",[]):
        raw=c["component_id"]; key=add_node("component",raw,c.get("name") or raw,
          {k:c.get(k) for k in ("component_type","summary","maturity","validation_status","potential_target_repository_ids","source_artifact_ids","reuse_constraints","review_status")},
          c.get("review_status"),["registry/registry.json#/components"])
        for aid in c.get("source_artifact_ids",[]): add_edge(key,"derived_from_artifact",artifact_nodes.get(aid),raw,"registry/registry.json#/components",epistemic="source_claim")
        for rid in c.get("potential_target_repository_ids",[]): add_edge(key,"candidate_target_repository",repo_nodes.get(rid),raw,"registry/registry.json#/components",epistemic="hypothesis")
    for d in registry.get("decisions",[]):
        raw=d.get("decision_id") or d.get("id")
        if raw:
            key=add_node("decision",raw,d.get("title") or d.get("summary") or raw,d,d.get("status"),["registry/registry.json#/decisions"])
            for rid in d.get("repository_ids",[]): add_edge(key,"decision_concerns_repository",repo_nodes.get(rid),raw,"registry/registry.json#/decisions")
    for run_path in sorted(REVIEWS.glob("*/run.json")) if REVIEWS.exists() and review_dir==REVIEWS else sorted(review_dir.glob("*/run.json")):
        folder=run_path.parent; run=load(run_path); run_id=run.get("run_id",folder.name)
        run_key=add_node("review_run",run_id,run_id,{k:run.get(k) for k in ("overall_outcome","started_at","completed_at","trigger","blockers","inventory_coverage")},run.get("overall_outcome"),[str(run_path)])
        def records(filename):
            p=folder/filename
            return load(p) if p.exists() else []
        ev_nodes={}
        for e in records("evidence.json"):
            raw=e["evidence_id"]; src=e.get("source",{})
            ek=add_node("evidence",raw,src.get("path") or raw,{"run_id":run_id,"evidence_type":e.get("evidence_type"),"source":src,"epistemic_status":e.get("epistemic_status"),"content_identity":e.get("content_identity"),"excerpt":e.get("excerpt"),"limitations":e.get("limitations",[])},e.get("epistemic_status"),[str(folder/"evidence.json")])
            ev_nodes[raw]=ek; add_edge(run_key,"collected_evidence",ek,run_id,str(run_path))
            if src.get("repository_id"): add_edge(ek,"evidence_about_repository",repo_nodes.get(src["repository_id"]),raw,str(folder/"evidence.json"),epistemic=e.get("epistemic_status","observed"),revision=src.get("revision"))
        for f in records("findings.json"):
            raw=f["finding_id"]; fk=add_node("finding",raw,f.get("statement") or raw,{k:f.get(k) for k in ("run_id","workstream","repository_id","category","statement","epistemic_status","severity","confidence","impact","scope_limitations","disposition")},f.get("disposition"),[str(folder/"findings.json")])
            add_edge(run_key,"produced_finding",fk,run_id,str(folder/"findings.json"))
            if f.get("repository_id"): add_edge(fk,"finding_about_repository",repo_nodes.get(f["repository_id"]),raw,str(folder/"findings.json"),epistemic=f.get("epistemic_status","observed"))
            for ref in f.get("evidence_refs",[]): add_edge(fk,"supported_by_evidence",ev_nodes.get(ref),raw,str(folder/"findings.json"),epistemic=f.get("epistemic_status","observed"))
        for r in records("recommendations.json"):
            raw=r["recommendation_id"]; rk=add_node("recommendation",raw,r.get("title") or raw,{k:r.get(k) for k in ("run_id","workstream","title","rationale","target_repository_ids","priority","impact","effort","dependencies","risks","status","disposition_rationale","implementation_refs")},r.get("status"),[str(folder/"recommendations.json")])
            add_edge(run_key,"produced_recommendation",rk,run_id,str(folder/"recommendations.json"))
            for ref in r.get("evidence_refs",[]): add_edge(rk,"supported_by_evidence",ev_nodes.get(ref),raw,str(folder/"recommendations.json"),epistemic="source_claim")
            for rid in r.get("target_repository_ids",[]): add_edge(rk,"recommendation_targets_repository",repo_nodes.get(rid),raw,str(folder/"recommendations.json"),epistemic="source_claim")
        for v in records("validations.json"):
            raw=v["validation_id"]; vk=add_node("validation",raw,raw,{k:v.get(k) for k in ("run_id","target","method","status","observed_at","finished_at","result_summary","limitations")},v.get("status"),[str(folder/"validations.json")])
            add_edge(run_key,"has_validation",vk,run_id,str(folder/"validations.json"))
            for ref in v.get("evidence_refs",[]): add_edge(vk,"supported_by_evidence",ev_nodes.get(ref),raw,str(folder/"validations.json"))
        for c in records("coverage.json"):
            raw=c.get("coverage_id")
            if raw:
                ck=add_node("coverage",raw,c.get("summary") or raw,c,c.get("coverage_state"),[str(folder/"coverage.json")])
                add_edge(run_key,"has_coverage_record",ck,run_id,str(folder/"coverage.json"))
    for filename,kind,id_field in (("changelog.json","change","entry_id"),("recommendations.json","recommendation","recommendation_id"),("ideas.json","idea","idea_id"),("runs.json","review_run","run_id")):
        p=logs_dir/filename
        if not p.exists(): continue
        for rec in load(p).get("entries",[]):
            raw=rec.get(id_field)
            if not raw: continue
            key=add_node(kind,raw,rec.get("title") or rec.get("summary") or rec.get("idea") or raw,rec,rec.get("status") or rec.get("outcome"),[str(p)])
            if kind=="change" and rec.get("repository_id"): add_edge(key,"change_in_repository",repo_nodes.get(rec["repository_id"]),raw,str(p.relative_to(ROOT)))
            if kind=="recommendation":
                for rid in rec.get("target_repository_ids",[]): add_edge(key,"recommendation_targets_repository",repo_nodes.get(rid),raw,str(p))
                target_name=rec.get("target_repository")
                match=next((rid for rid,r in repo_lookup.items() if r.get("full_name")==target_name),None)
                if match: add_edge(key,"recommendation_targets_repository",repo_nodes[match],raw,str(p),epistemic="source_claim")
            if kind=="idea":
                for project in rec.get("affected_projects",[]):
                    match=next((rid for rid,r in repo_lookup.items() if r.get("full_name")==project or r.get("name")==project),None)
                    if match: add_edge(key,"idea_affects_repository",repo_nodes[match],raw,str(p),epistemic="hypothesis")
            if kind=="review_run":
                for item in rec.get("repositories_inspected",[]):
                    match=next((rid for rid,r in repo_lookup.items() if r.get("full_name")==item.get("repository")),None)
                    if match: add_edge(key,"run_inspected_repository",repo_nodes[match],raw,str(p),epistemic="observed",revision=item.get("commit"))
    # Resolve implementation and run-ledger references after all node families exist.
    for node in list(nodes.values()):
        raw_id = node["node_id"].split(":", 1)[1]
        source_path = node.get("source_refs", ["derived"])[0]
        if node["node_type"] == "recommendation":
            for change_id in node.get("attributes", {}).get("implementation_refs", []):
                add_edge(node["node_id"], "recommendation_implemented_by_change",
                         nid("change", change_id), raw_id, source_path, epistemic="observed")
        if node["node_type"] == "review_run":
            attrs = node.get("attributes", {})
            for recommendation_id in attrs.get("recommendations_created", []):
                add_edge(node["node_id"], "run_created_recommendation",
                         nid("recommendation", recommendation_id), raw_id, source_path, epistemic="observed")
            for change_id in attrs.get("changelog_entries", []):
                add_edge(node["node_id"], "run_recorded_change",
                         nid("change", change_id), raw_id, source_path, epistemic="observed")
            for idea_id in attrs.get("idea_entries", []):
                add_edge(node["node_id"], "run_recorded_idea",
                         nid("idea", idea_id), raw_id, source_path, epistemic="observed")
    node_list=sorted(nodes.values(),key=lambda n:(n["node_type"],n["node_id"]))
    edge_list=sorted(edges.values(),key=lambda e:e["edge_id"])
    summary={}
    for n in node_list: summary["nodes_"+n["node_type"]]=summary.get("nodes_"+n["node_type"],0)+1
    for e in edge_list: summary["edges_"+e["edge_type"]]=summary.get("edges_"+e["edge_type"],0)+1
    return {"schema_version":"1.0.0","projection_type":"derived_knowledge_graph","generated_at":generated_at or datetime.now(timezone.utc).isoformat(),"source_registry":{"registry_id":registry.get("registry_id","unknown"),"schema_version":registry.get("schema_version","unknown"),"source_revision":source_revision},"nodes":node_list,"edges":edge_list,"summary":summary}

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--output",type=Path,default=ROOT/"registry/graph/graph.json"); parser.add_argument("--source-revision",default=os.environ.get("GITHUB_SHA")); args=parser.parse_args()
    graph=build_graph(load(REGISTRY),source_revision=args.source_revision)
    args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(json.dumps(graph,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(f"nodes={len(graph['nodes'])} edges={len(graph['edges'])} output={args.output}")
    for k,v in sorted(graph["summary"].items()): print(f"{k}={v}")
if __name__=="__main__": main()
