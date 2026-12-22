"""Read-only interchange endpoints for the unified 16-sector platform.

Each sector Atlas exposes the same four documents so that the Network Dynamics Engine, the Regulatory
Intelligence Knowledge Graph and the Autonomous Cyber Defense platform can consume any sector without
sector-specific code. Everything here is published, public-classified content (`public_filter`), keyed by
the same stable `prefix:slug` keys the knowledge graph uses. Nothing describes a real facility or utility.
"""
from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import func, select

from sector_core import models as m
from sector_core.disclosure import public_filter
from sector_core.sectors import current_sector

from ..deps import Db

router = APIRouter(prefix="/platform", tags=["platform integration"])

SCHEMA_VERSION = "1.0"
CONSTRAINTS = {
    "finest_geography": "state",
    "facility_level_data": False,
    "content_status": "published records with a public classification only",
    "security_content": "defensive and educational only",
    "statistics": "every observation keeps its own period, source and dataset version; missing values are null, never zero",
}


def _envelope(db, kind: str) -> dict:
    cfg = current_sector()
    sector = db.scalar(select(m.Sector).where(m.Sector.is_primary.is_(True)))
    return {"schema_version": SCHEMA_VERSION, "document": kind,
            "sector": {"slug": cfg.slug, "number": cfg.number, "name": sector.name if sector else cfg.slug, "srma": sector.srma if sector else None}}


def _edges(db, keys: set[str], rel_types: tuple[str, ...] | None = None) -> list[dict]:
    q = select(m.KnowledgeGraphEdge).where(public_filter(m.KnowledgeGraphEdge))
    if rel_types:
        q = q.where(m.KnowledgeGraphEdge.rel_type.in_(rel_types))
    return [{"source": e.source_key, "target": e.target_key, "rel": e.rel_type, "confidence": e.confidence, "verification_status": e.verification_status,
             "source_slug": e.source_slug} for e in db.scalars(q) if e.source_key in keys or e.target_key in keys]


@router.get("/manifest")
def manifest(db: Db) -> dict:
    """What this sector Atlas holds and where to fetch it: the entry point for a platform aggregator."""
    cfg = current_sector()
    node_types = dict(db.execute(select(m.KnowledgeGraphNode.type, func.count()).where(public_filter(m.KnowledgeGraphNode)).group_by(m.KnowledgeGraphNode.type)).all())
    edge_types = dict(db.execute(select(m.KnowledgeGraphEdge.rel_type, func.count()).where(public_filter(m.KnowledgeGraphEdge)).group_by(m.KnowledgeGraphEdge.rel_type)).all())
    datasets = []
    for ds in db.scalars(select(m.Dataset).order_by(m.Dataset.slug)):
        pub = [v for v in ds.versions if v.status == "published"]
        if pub:
            v = pub[-1]
            datasets.append({"slug": ds.slug, "name": ds.name, "source": ds.source.slug, "version": v.version_label, "retrieved_at": v.retrieved_at.isoformat(), "rows": v.row_count})
    return {**_envelope(db, "manifest"), "product": cfg.product_name, "classification_roots": list(cfg.classification_roots), "constraints": CONSTRAINTS,
            "graph": {"node_types": node_types, "edge_types": edge_types, "key_format": "prefix:slug (for example regulation:safe-drinking-water-act, control:network-segmentation, sector:energy)"},
            "datasets": datasets,
            "documents": {"network": "/api/v1/platform/network", "regulatory_graph": "/api/v1/platform/regulatory-graph", "cyber_defense": "/api/v1/platform/cyber-defense"},
            "related_endpoints": {"knowledge_graph": "/api/v1/graph", "graph_export": "/api/v1/graph/export", "observations": "/api/v1/observations", "metrics": "/api/v1/metrics",
                                  "data_registry": "/api/v1/data/registry", "openapi": "/openapi.json"}}


@router.get("/network")
def network(db: Db) -> dict:
    """Sector-level dependency network for the Network Dynamics Engine: typed, directed, unweighted edges."""
    cfg = current_sector()
    rels = list(db.scalars(select(m.IndustryRelationship).where(public_filter(m.IndustryRelationship)).order_by(m.IndustryRelationship.id)))
    sectors = {f"sector:{s.slug}": s for s in db.scalars(select(m.Sector))}
    nodes: dict[str, dict] = {k: {"key": k, "type": "sector", "label": s.name, "number": s.number, "is_primary": s.is_primary} for k, s in sectors.items()}
    edges = []
    for r in rels:
        if r.kind == "supply_chain_node":
            nodes[r.from_key] = {"key": r.from_key, "type": "category", "label": r.from_label, "layer": r.details.get("layer")}
        elif r.kind in ("cross_sector", "supply_chain"):
            for key, label in ((r.from_key, r.from_label), (r.to_key, r.to_label)):
                nodes.setdefault(key, {"key": key, "type": "category", "label": label})
            edges.append({"source": r.from_key, "target": r.to_key, "layer": r.kind, "rel": r.rel_type, "exchanged": r.exchanged, "description": r.description,
                          "confidence": r.confidence, "evidence_status": r.evidence_status, "sources": r.source_refs or [], "weight": None})
    return {**_envelope(db, "network"), "primary_node": f"sector:{cfg.slug}", "nodes": list(nodes.values()), "edges": edges,
            "semantics": {"direction": "source supplies or enables target", "weight": "null: no quantities are ingested, so no edge is weighted",
                          "layers": {"cross_sector": "dependencies between the sixteen critical infrastructure sectors", "supply_chain": "category-level value chain inside and around this sector"}},
            "simulation_models": [{"slug": s.slug, "name": s.name, "summary": s.summary} for s in db.scalars(select(m.SimulationModel).where(public_filter(m.SimulationModel)).order_by(m.SimulationModel.slug))],
            "note": "Sector- and category-level relationships only. Dynamics run on fictional systems in the Simulation Laboratory; no real network is described."}


@router.get("/regulatory-graph")
def regulatory_graph(db: Db) -> dict:
    """Regulatory instruments with status, verification date and version history, plus their graph edges."""
    docs = list(db.scalars(select(m.RegulatoryDocument).where(public_filter(m.RegulatoryDocument)).order_by(m.RegulatoryDocument.slug)))
    keys = {f"regulation:{d.slug}" for d in docs}
    return {**_envelope(db, "regulatory_graph"),
            "instruments": [{"key": f"regulation:{d.slug}", "slug": d.slug, "name": d.name, "category": d.category, "doc_type": d.doc_type, "issuing_authority": d.issuing_authority,
                             "jurisdiction": d.jurisdiction, "legal_status": d.legal_status, "last_verified": d.last_verified.isoformat() if d.last_verified else None,
                             "publication_date": d.publication_date, "revision_date": d.revision_date, "effective_date": d.effective_date, "official_url": d.official_url,
                             "summary": d.summary, "sources": d.source_refs or [], "route": f"/regulations/{d.slug}",
                             "versions": [{"label": v.label, "date": v.date, "change_summary": v.change_summary} for v in d.versions]} for d in docs],
            "edges": _edges(db, keys),
            "note": "Summaries, not legal text. Every instrument carries the status recorded when it was last verified; re-verify against the official source before relying on it."}


@router.get("/cyber-defense")
def cyber_defense(db: Db) -> dict:
    """Defensive catalogue for the Autonomous Cyber Defense platform: threat categories, controls and technologies."""
    def rows(model, prefix, extra=lambda r: {}):
        return [{"key": f"{prefix}:{r.slug}", "slug": r.slug, "name": r.name, "category": r.category, "summary": r.summary,
                 "last_verified": r.last_verified.isoformat() if r.last_verified else None, "sources": r.source_refs or [], **extra(r)}
                for r in db.scalars(select(model).where(public_filter(model)).order_by(model.slug))]
    threats = rows(m.ThreatCategory, "threat")
    controls = rows(m.SecurityControl, "control", lambda r: {"csf_function": r.details.get("csf_function"), "objective": r.details.get("objective"),
                                                             "ot_safety_note": r.details.get("ot_safety_note"), "threats_addressed": r.details.get("threats_addressed") or []})
    technologies = rows(m.Technology, "technology", lambda r: {"layer": r.details.get("layer")})
    keys = {x["key"] for x in threats + controls + technologies}
    return {**_envelope(db, "cyber_defense"), "framework": "Controls are grouped by NIST Cybersecurity Framework 2.0 function.",
            "threat_categories": threats, "controls": controls, "technologies": technologies, "edges": _edges(db, keys),
            "note": "Generic, defensive, educational content. It contains no indicators of compromise, exploit detail, network data or information about any real utility, "
                    "and operational changes to control systems need local engineering and safety review."}
