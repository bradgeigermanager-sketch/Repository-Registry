#!/usr/bin/env python3
"""Validate the derived Registry knowledge graph and all graph references."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1]
SCHEMA=ROOT/"schemas"/"knowledge-graph.schema.json"
DEFAULT=ROOT/"registry"/"graph"/"graph.json"
def validate_graph(graph,schema=None):
    schema=schema or json.loads(SCHEMA.read_text(encoding="utf-8"))
    errors=[f"schema {'/'.join(map(str,e.path))}: {e.message}" for e in Draft202012Validator(schema).iter_errors(graph)]
    nodes=graph.get("nodes",[]); edges=graph.get("edges",[]); ids=[n.get("node_id") for n in nodes]; known=set(ids)
    if len(ids)!=len(known): errors.append("duplicate node_id")
    edge_ids=[e.get("edge_id") for e in edges]
    if len(edge_ids)!=len(set(edge_ids)): errors.append("duplicate edge_id")
    triples=set(); node_map={n.get("node_id"):n for n in nodes}
    for e in edges:
        eid=e.get("edge_id","<unknown>"); source=e.get("source_node_id"); target=e.get("target_node_id")
        if source not in known: errors.append(f"{eid}: unresolved source node {source}")
        if target not in known: errors.append(f"{eid}: unresolved target node {target}")
        if source==target: errors.append(f"{eid}: self-loop is not permitted")
        triple=(source,e.get("edge_type"),target)
        if triple in triples: errors.append(f"{eid}: duplicate typed edge {triple}")
        triples.add(triple)
        for ref in e.get("evidence_node_ids",[]):
            if ref not in known: errors.append(f"{eid}: unresolved evidence node {ref}")
            elif node_map[ref].get("node_type")!="evidence": errors.append(f"{eid}: evidence reference is not an evidence node: {ref}")
    actual_summary={}
    for node in nodes:
        key="nodes_"+node.get("node_type","unknown")
        actual_summary[key]=actual_summary.get(key,0)+1
    for edge in edges:
        key="edges_"+edge.get("edge_type","unknown")
        actual_summary[key]=actual_summary.get(key,0)+1
    if graph.get("summary") != actual_summary:
        errors.append("summary counts do not match graph nodes and edges")
    return errors
def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--graph",type=Path,default=DEFAULT); args=parser.parse_args()
    graph=json.loads(args.graph.read_text(encoding="utf-8")); errors=validate_graph(graph)
    for e in errors: print(e)
    print(f"graph_nodes={len(graph.get('nodes',[]))} graph_edges={len(graph.get('edges',[]))}")
    print("knowledge_graph_validation=PASS" if not errors else "knowledge_graph_validation=FAIL")
    return 0 if not errors else 1
if __name__=="__main__": sys.exit(main())
