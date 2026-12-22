"""Public read-only endpoints. Everything here passes the server-side disclosure filter."""
from __future__ import annotations

import csv
import io
from collections import Counter, defaultdict
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Response
from sqlalchemy import func, or_, select

from atlas_analytics import observations as obs
from atlas_research.index import get_index
from sector_core import models as m
from sector_core.disclosure import public_filter, scrub
from sector_core.registry import CONTENT_TYPES, PREFIX_TO_TYPE, parse_related
from sector_core.sectors import current_sector
from sector_core.settings import get_settings

from ..deps import Db

router = APIRouter()


# ----------------------------------------------------------------------------- helpers
def _sources(db, slugs: list[str]) -> list[dict]:
    if not slugs:
        return []
    rows = {s.slug: s for s in db.scalars(select(m.Source).where(m.Source.slug.in_(slugs)))}
    return [{"slug": s, "name": rows[s].name, "publisher": rows[s].publisher, "url": rows[s].url or None, "license": rows[s].license}
            for s in slugs if s in rows]


def _node_lookup(db, keys: list[str]) -> dict[str, m.KnowledgeGraphNode]:
    if not keys:
        return {}
    return {n.key: n for n in db.scalars(select(m.KnowledgeGraphNode).where(m.KnowledgeGraphNode.key.in_(keys), public_filter(m.KnowledgeGraphNode)))}


def _list_item(ct, rec) -> dict:
    d = {"slug": rec.slug, "name": rec.name, "category": rec.category, "summary": rec.summary, "route": ct.route_for(rec),
         "classification": rec.classification, "last_verified": rec.last_verified.isoformat() if rec.last_verified else None}
    for col in ct.columns:
        d[col] = getattr(rec, col)
    if ct.table == "chemicals":
        d.update(molecular_formula=rec.molecular_formula, molecular_weight=rec.molecular_weight, has_structure=rec.structure_kind is not None)
    if ct.table == "technologies":
        d["layer"] = (rec.details or {}).get("layer")
    if ct.table == "security_controls":
        d["csf_function"] = (rec.details or {}).get("csf_function")
        d["threats_addressed"] = (rec.details or {}).get("threats_addressed") or []
    if ct.table == "segments":
        d["naics"] = (rec.extra or {}).get("naics") or []
    if ct.table == "learning_courses":
        d["lessons"] = len(rec.modules)
        d["questions"] = len(rec.quizzes)
    if ct.table == "organizations":
        d["parent"] = rec.parent_slug
    return d


# ----------------------------------------------------------------------------- generic content
@router.get("/content/{table}", tags=["content"])
def list_content(table: str, db: Db, q: str | None = None, category: str | None = None, module: str | None = None,
                 family: str | None = None, doc_type: str | None = None) -> dict:
    ct = CONTENT_TYPES.get(table)
    if ct is None:
        raise HTTPException(404, "Unknown content type")
    query = select(ct.model).where(public_filter(ct.model)).order_by(ct.model.id)
    if category:
        query = query.where(ct.model.category == category)
    if module and hasattr(ct.model, "module"):
        query = query.where(ct.model.module == module)
    if doc_type and hasattr(ct.model, "doc_type"):
        query = query.where(ct.model.doc_type == doc_type)
    if q:
        like = f"%{q.lower()}%"
        conds = [func.lower(ct.model.name).like(like), func.lower(ct.model.summary).like(like)]
        if table == "chemicals":
            conds += [ct.model.cas.like(like), func.lower(ct.model.molecular_formula).like(like), func.lower(ct.model.iupac_name).like(like)]
        query = query.where(or_(*conds))
    rows = list(db.scalars(query))
    if family and table == "chemicals":
        rows = [r for r in rows if family in (r.families or [])]
    if q and table == "chemicals":
        ql = q.lower()
        extra = [r for r in db.scalars(select(ct.model).where(public_filter(ct.model))) if r not in rows and any(ql in s.lower() for s in (r.synonyms or []))]
        rows += [r for r in extra if not family or family in (r.families or [])]
    cats = Counter(r.category for r in db.scalars(select(ct.model).where(public_filter(ct.model))) if r.category)
    return {"type": table, "label": ct.label, "count": len(rows), "categories": [{"name": k, "count": v} for k, v in cats.items()],
            "items": [_list_item(ct, r) for r in rows]}


@router.get("/content/{table}/{slug}", tags=["content"])
def get_content(table: str, slug: str, db: Db) -> dict:
    ct = CONTENT_TYPES.get(table)
    if ct is None:
        raise HTTPException(404, "Unknown content type")
    rec = db.scalar(select(ct.model).where(ct.model.slug == slug, public_filter(ct.model)))
    if rec is None:
        raise HTTPException(404, "Not found")
    key = f"{ct.prefix}:{slug}"
    out = _list_item(ct, rec) | {"key": key, "type": table, "type_label": ct.label, "details": rec.details or {}, "sources": _sources(db, rec.source_refs or [])}
    # Related entities come from the knowledge graph (both directions), so they always resolve to real, public records.
    edges = list(db.scalars(select(m.KnowledgeGraphEdge).where(
        or_(m.KnowledgeGraphEdge.source_key == key, m.KnowledgeGraphEdge.target_key == key), public_filter(m.KnowledgeGraphEdge))))
    others = [e.target_key if e.source_key == key else e.source_key for e in edges]
    nodes = _node_lookup(db, others)
    related = []
    for e in edges:
        other = e.target_key if e.source_key == key else e.source_key
        n = nodes.get(other)
        if n is None or n.type == "Source":
            continue
        related.append({"key": other, "label": n.label, "type": n.type, "route": n.route, "rel": e.rel_type,
                        "direction": "out" if e.source_key == key else "in", "confidence": e.confidence})
    out["related"] = related
    if table == "regulatory_documents":
        out["versions"] = [{"label": v.label, "date": v.date, "change_summary": v.change_summary} for v in rec.versions]
    elif table == "incidents":
        out["lessons"] = [{"lesson": l.lesson, "kind": l.kind, "evidence_status": l.evidence_status} for l in rec.lessons]
    elif table == "learning_courses":
        out["modules"] = [{"slug": x.slug, "title": x.title, "body": x.body, "key_terms": x.key_terms, "see_also": x.see_also} for x in rec.modules]
        out["quiz"] = [{"id": x.id, "question": x.question, "options": x.options} for x in rec.quizzes]  # answers are checked server-side
    elif table == "chemicals":
        out.update(inchikey=rec.inchikey, structure_kind=rec.structure_kind, properties_source=rec.properties_source,
                   properties_retrieved=rec.properties_retrieved.isoformat() if rec.properties_retrieved else None,
                   identifiers=[{"system": i.system, "value": i.value, "source": i.source_slug} for i in rec.identifiers])
        fams = {f.slug: f.name for f in db.scalars(select(m.ChemicalFamily))}
        out["family_names"] = [{"slug": f, "name": fams.get(f, f)} for f in rec.families or []]
    elif table == "industry_categories":
        out["crosswalk"] = [{"system": c.system, "code": c.code, "title": c.title, "note": c.note}
                            for c in db.scalars(select(m.IndustryClassification).where(m.IndustryClassification.industry_category_id == rec.id))]
    elif table == "segments":
        out["naics"] = (rec.extra or {}).get("naics") or []
    return scrub(out)


@router.get("/chemicals/{slug}/structure", tags=["content"])
def chemical_structure(slug: str, db: Db) -> Response:
    rec = db.scalar(select(m.Chemical).where(m.Chemical.slug == slug, public_filter(m.Chemical)))
    if rec is None or not rec.structure_sdf:
        raise HTTPException(404, "No structure record for this substance")
    return Response(rec.structure_sdf, media_type="chemical/x-mdl-sdfile", headers={"X-Structure-Kind": rec.structure_kind or "", "Cache-Control": "public, max-age=86400"})


@router.post("/courses/{slug}/check", tags=["content"])
def check_quiz(slug: str, answers: dict[str, int], db: Db) -> dict:
    """Score a quiz attempt. Nothing is stored: guest progress lives in the browser."""
    course = db.scalar(select(m.LearningCourse).where(m.LearningCourse.slug == slug, public_filter(m.LearningCourse)))
    if course is None:
        raise HTTPException(404, "Not found")
    results, correct = [], 0
    for q in course.quizzes:
        chosen = answers.get(str(q.id))
        ok = chosen == q.answer_index
        correct += ok
        results.append({"id": q.id, "chosen": chosen, "correct": ok, "answer_index": q.answer_index, "explanation": q.explanation})
    total = len(course.quizzes)
    return {"course": slug, "correct": correct, "total": total, "passed": total > 0 and correct / total >= 0.7, "results": results}


# ----------------------------------------------------------------------------- overview
@router.get("/overview", tags=["statistics"])
def overview(db: Db) -> dict:
    regions = obs.region_names(db)
    sector = db.scalar(select(m.Sector).where(m.Sector.is_primary.is_(True)))

    def kpi(id_: str, label: str, metric: str, entity: str, *, dataset: str | None = None, period: str | None = None, group: str = "Economy", note: str | None = None):
        if period:
            rows = obs.fetch(db, metric=metric, entity_key=entity, region="US", dataset=dataset, period=period)
            o = rows[0] if rows else None
        else:
            o = obs.latest(db, metric, entity, dataset=dataset)
        if o is None:
            return None
        return {"id": id_, "label": label, "group": group, "note": note, "observation": obs.full(o, regions)}

    sdw, usgs, cbp, bls = "epa-sdwis-inventory", "usgs-water-use-2015", "census-cbp-water", "bls-water-series"
    specs = [
        ("pws-cws", "Community water systems", "pws-active-systems", "pws:cws", dict(dataset=sdw, group="Drinking water", note="Systems that serve the same people year-round. Most are very small; most people are served by a few large systems.")),
        ("pws-cws-pop", "People served by community water systems", "pws-population-served", "pws:cws", dict(dataset=sdw, group="Drinking water", note="Sum of what systems report; people served by two systems are counted twice.")),
        ("pws-all", "Active public water systems, all types", "pws-active-systems", "pws:all", dict(dataset=sdw, group="Drinking water", note="Includes schools, workplaces, campgrounds and other non-community systems.")),
        ("pws-very-small", "Very small community systems (500 people or fewer)", "pws-active-systems", "pws:cws:size-very-small", dict(dataset=sdw, group="Drinking water")),
        ("pws-very-large-pop", "People served by very large community systems (over 100,000)", "pws-population-served", "pws:cws:size-very-large", dict(dataset=sdw, group="Drinking water")),
        ("potw", "Publicly owned treatment works", "potw-count", "potw:all", dict(group="Wastewater")),
        ("potw-pop", "People served by publicly owned treatment works", "potw-population-served", "potw:all", dict(group="Wastewater", note="EPA states this is 82 percent of the population; most of the rest use septic systems.")),
        ("use-public", "Public-supply withdrawals", "water-withdrawals", "use:public-supply", dict(dataset=usgs, group="Water use", note="Reference year 2015, the latest complete national compilation.")),
        ("use-total", "Total water withdrawals, all uses", "water-withdrawals", "use:total", dict(dataset=usgs, group="Water use", note="Withdrawals, not consumption: much of this water returns to its source.")),
        ("use-pop", "People supplied by public systems (USGS estimate)", "population-served-public-supply", "use:public-supply", dict(dataset=usgs, group="Water use")),
        ("use-self", "People on self-supplied household water", "population-self-supplied", "use:domestic-self-supplied", dict(dataset=usgs, group="Water use", note="Mostly private wells, which the Safe Drinking Water Act does not regulate.")),
        ("dw-need", "Drinking water infrastructure need over 20 years", "dw-infrastructure-need", "need:total", dict(group="Infrastructure economics", note="A needs estimate in January 2021 dollars - not spending or a funding gap.")),
        ("dw-need-pipes", "of which distribution and transmission", "dw-infrastructure-need", "need:distribution-transmission", dict(group="Infrastructure economics")),
        ("cw-need", "Clean water infrastructure need over 20 years (reported)", "cw-infrastructure-need", "need:clean-water-total", dict(group="Infrastructure economics", note="Wastewater, stormwater, decentralized and nonpoint source needs in January 2022 dollars. Not comparable with the drinking water figure.")),
        ("cw-need-ww", "of which wastewater", "cw-need-by-category", "need:clean-water-wastewater", dict(group="Infrastructure economics")),
        ("cpi-water", "Consumer price index: water and sewerage maintenance", "consumer-price-index", "cpi:water-and-sewerage", dict(dataset=bls, group="Infrastructure economics", note="December 1997 = 100. An index of price change, not a bill.")),
        ("ces-emp", "Private-sector employment in water, sewage and other systems", "employment", "naics:2213", dict(dataset=bls, group="Workforce", note="Private employers only. Most utility workers are local government employees and are not in this series.")),
        ("cbp-estab", "Private-sector establishments (NAICS 2213)", "establishments", "naics:2213", dict(dataset=cbp, group="Workforce", note="Establishments with paid employees; government-owned utilities are largely out of scope.")),
        ("cbp-pay", "Private-sector annual payroll (NAICS 2213)", "annual-payroll", "naics:2213", dict(dataset=cbp, group="Workforce")),
        ("tri-water", "Industrial discharges to surface water (TRI)", "tri-water-releases", "tri:all-industries", dict(group="Environment", note="A reported quantity is not a measure of exposure, toxicity, harm or violation.")),
        ("tri-potw", "Industrial transfers to treatment works (TRI)", "tri-potw-transfers", "tri:all-industries", dict(group="Environment", note="What TRI-reporting industry sends to wastewater utilities through the sewer.")),
    ]
    kpis = [k for k in (kpi(i, l, mt, e, **kw) for i, l, mt, e, kw in specs) if k]

    # Comparison panel: who withdraws water in the United States (one source, one year, one unit).
    comparison = [obs.full(o, regions) for o in obs.fetch(db, dataset=usgs, region="US", metric="water-withdrawals") if o.entity_key != "use:total"]

    not_available = [
        {"label": "Household water and sewer bills and utility rates", "reason": "No federal dataset publishes them. Rate surveys by sector associations are proprietary. The consumer price index shows the change in prices, not their level.", "source": "bls-cpi"},
        {"label": "Total utility workforce including local government", "reason": "Not ingested. Available from the Census Annual Survey of Public Employment and Payroll and BLS QCEW; the series shown cover private employers only.", "source": "bls-ces"},
        {"label": "Utility revenue, operating and capital spending", "reason": "Not ingested. Available from the Census Annual Survey of State and Local Government Finances.", "source": "census-govs"},
        {"label": "Drinking water violations and compliance", "reason": "Not ingested. SDWIS violation records need careful aggregation and context before they can be shown responsibly at state level.", "source": "epa-sdwis"},
        {"label": "Condition of rivers, lakes and estuaries", "reason": "Not ingested. EPA's ATTAINS service requires an api.data.gov key (ATLAS_DATA_GOV_API_KEY); the adapter is planned.", "source": "epa-attains"},
        {"label": "Wastewater discharge monitoring (NPDES)", "reason": "Not ingested. EPA's ECHO services were not reachable by an automated client when the data was gathered.", "source": "epa-npdes"},
        {"label": "Water use after 2015", "reason": "Not ingested. USGS now publishes model-based estimates for selected categories; the 2015 compilation is the latest covering every category.", "source": "usgs-water-use"},
        {"label": "Lead service line counts", "reason": "Not ingested. EPA published service-line projections with its DWINSA updates.", "source": "epa-dwinsa"},
    ]

    dims = obs.distinct_dimensions(db)
    years = sorted({d["period"][:4] for d in dims if d["period"][:4].isdigit()})
    datasets = []
    for ds in db.scalars(select(m.Dataset).order_by(m.Dataset.name)):
        pub = [v for v in ds.versions if v.status == "published"]
        latest = pub[-1] if pub else None
        datasets.append({"slug": ds.slug, "name": ds.name, "source": ds.source.name, "loaded": latest is not None,
                         "retrieved_at": latest.retrieved_at.isoformat() if latest else None, "row_count": latest.row_count if latest else None,
                         "update_frequency": ds.update_frequency})
    industries = db.scalar(select(func.count()).select_from(m.Industry)) or 0
    return {
        "sector": {"slug": sector.slug, "name": sector.name, "number": sector.number, "description": sector.description, "srma": sector.srma,
                   "sources": _sources(db, ["cisa-water-sector", "epa-water-resilience", "cisa-sectors"]), "product_name": current_sector().product_name},
        "kpis": kpis, "comparison": comparison, "not_available": not_available,
        "coverage": {
            "industry_categories": industries,
            "industry_groups": db.scalar(select(func.count()).select_from(m.Industry).where(m.Industry.level == 4)) or 0,
            "chemicals_profiled": db.scalar(select(func.count()).select_from(m.Chemical).where(public_filter(m.Chemical))) or 0,
            "observations": sum(d["n"] for d in dims),
            "first_year": years[0] if years else None, "last_year": years[-1] if years else None,
            "datasets_loaded": sum(1 for d in datasets if d["loaded"]), "datasets_registered": len(datasets),
        },
        "datasets": datasets,
    }


# ----------------------------------------------------------------------------- observations
@router.get("/metrics", tags=["statistics"])
def metrics(db: Db) -> dict:
    dims = obs.distinct_dimensions(db)
    by_metric: dict[str, dict[str, Any]] = {}
    for d in dims:
        e = by_metric.setdefault(d["metric"], {"entities": {}, "levels": set(), "periods": set(), "n": 0})
        e["entities"][d["entity_key"]] = d["entity_label"]
        e["levels"].add(d["level"]); e["periods"].add(d["period"]); e["n"] += d["n"]
    out = []
    for mt in db.scalars(select(m.Metric).order_by(m.Metric.domain, m.Metric.name)):
        e = by_metric.get(mt.slug)
        out.append({"slug": mt.slug, "name": mt.name, "definition": mt.definition, "unit": mt.unit, "domain": mt.domain,
                    "methodology": mt.methodology, "limitations": mt.limitations, "observations": e["n"] if e else 0,
                    "entities": [{"key": k, "label": v} for k, v in sorted(e["entities"].items())] if e else [],
                    "levels": sorted(e["levels"]) if e else [], "periods": sorted(e["periods"]) if e else []})
    return {"metrics": out}


@router.get("/observations", tags=["statistics"])
def observations(db: Db, metric: str | None = None, entity: str | None = None, region: str | None = None, level: str | None = None,
                 period: str | None = None, dataset: str | None = None, domain: str | None = None, version: int | None = None,
                 format: str = Query("json", pattern="^(json|csv)$"), limit: int = Query(2000, ge=1, le=20000)) -> Any:
    rows = obs.fetch(db, limit=limit, metric=metric, entity_key=entity, region=region, region_level=level, period=period,
                     dataset=dataset, domain=domain, version_id=version)
    regions = obs.region_names(db)
    if format == "csv":
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["metric", "metric_definition", "entity_key", "entity_label", "region_code", "region_name", "period", "value", "unit",
                    "suppression_status", "quality_flag", "coverage", "note", "source", "source_url", "dataset", "dataset_version", "retrieved_at",
                    "last_verified", "methodology", "limitations"])
        for o in rows:
            v, ds = o.dataset_version, o.dataset_version.dataset
            # An empty value cell means "missing/suppressed" (see suppression_status). It is never written as 0.
            w.writerow([o.metric.slug, o.metric.definition, o.entity_key, o.entity_label, o.region_code, regions[o.region_code].name, o.period,
                        "" if o.value is None else repr(o.value) if o.value != int(o.value) else int(o.value), o.unit, o.suppression_status,
                        o.quality_flag or "", o.coverage or "", o.note or "", o.source.name, o.source.url or "", ds.slug, v.version_label,
                        v.retrieved_at.isoformat(), v.verified_at.isoformat() if v.verified_at else "", ds.methodology or "", ds.limitations or ""])
        name = "-".join(filter(None, ["atlas", metric, entity.replace(":", "") if entity else None, period])) or "atlas-observations"
        return Response(buf.getvalue(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{name}.csv"'})
    prov: dict[str, dict] = {}
    for o in rows:
        prov.setdefault(o.dataset_version.dataset.slug, obs.provenance(o) | {"metric": None})
    return {"count": len(rows), "truncated": len(rows) == limit, "rows": [obs.compact(o) | {"region_name": regions[o.region_code].name} for o in rows],
            "provenance": prov}


@router.get("/observations/{obs_id}", tags=["statistics"])
def observation(obs_id: int, db: Db) -> dict:
    o = db.scalar(select(m.StatisticalObservation).where(m.StatisticalObservation.id == obs_id, public_filter(m.StatisticalObservation)))
    if o is None or o.dataset_version.status != "published":
        raise HTTPException(404, "Not found")
    return obs.full(o, obs.region_names(db))


# ----------------------------------------------------------------------------- industries
@router.get("/industries", tags=["taxonomy"])
def industries(db: Db) -> dict:
    est: dict[str, Any] = {}
    period = None
    cfg = current_sector()
    latest = obs.latest(db, "establishments", cfg.primary_entity, dataset=cfg.business_dataset)
    if latest is not None:
        period = latest.period
        for o in obs.fetch(db, metric="establishments", region="US", dataset=cfg.business_dataset, period=period):
            est[o.entity_key.split(":")[1]] = o.value
    rows = list(db.scalars(select(m.Industry).order_by(m.Industry.code)))
    cats = list(db.scalars(select(m.IndustryCategory).where(public_filter(m.IndustryCategory)).order_by(m.IndustryCategory.id)))
    cw = defaultdict(list)
    for c in db.scalars(select(m.IndustryClassification)):
        cw[c.industry_category_id].append({"system": c.system, "code": c.code, "title": c.title, "note": c.note})
    prov = obs.provenance(latest) if latest else None
    return {
        "classification_system": rows[0].classification_system if rows else None,
        "industries": [{"code": r.code, "title": r.title, "level": r.level, "parent": r.parent_code, "description": r.description, "examples": r.examples,
                        "establishments": est.get(r.code)} for r in rows],
        "establishments_period": period, "establishments_provenance": prov,
        "ecosystem": [{"slug": c.slug, "name": c.name, "summary": c.summary, "details": c.details, "crosswalk": cw.get(c.id, []), "route": f"/ecosystem/{c.slug}"} for c in cats],
        "note": "NAICS 2213 is the statistical footprint of privately operated water and sewage systems. Most U.S. water and wastewater utilities are owned by local governments and are not counted as NAICS 2213 establishments in business statistics. The other branches are supplier, service and regulator industries shown for context.",
        "sources": _sources(db, ["census-naics"]),
    }


@router.get("/industries/{code}", tags=["taxonomy"])
def industry(code: str, db: Db) -> dict:
    ind = db.scalar(select(m.Industry).where(m.Industry.code == code))
    if ind is None:
        raise HTTPException(404, "Not found")
    regions = obs.region_names(db)
    children = list(db.scalars(select(m.Industry).where(m.Industry.parent_code == code).order_by(m.Industry.code)))
    chain, cur = [], ind
    while cur.parent_code:
        cur = db.scalar(select(m.Industry).where(m.Industry.code == cur.parent_code))
        if cur is None:
            break
        chain.insert(0, {"code": cur.code, "title": cur.title})
    national = obs.fetch(db, entity_key=f"naics:{code}", region="US")
    series: dict[str, list] = defaultdict(list)
    for o in national:
        series[f"{o.metric.slug}|{o.dataset_version.dataset.slug}"].append(o)
    stats = []
    for key, rows in series.items():
        last = [r for r in rows if r.value is not None][-1:] or rows[-1:]
        stats.append({"metric": rows[0].metric.slug, "dataset": rows[0].dataset_version.dataset.slug, "latest": obs.full(last[0], regions),
                      "series": [{"period": r.period, "value": r.value, "suppression_status": r.suppression_status, "quality_flag": r.quality_flag} for r in rows]})
    chems = [{"slug": c.slug, "name": c.name, "summary": c.summary, "formula": c.molecular_formula}
             for c in db.scalars(select(m.Chemical).where(public_filter(m.Chemical)))
             if any(str(x) == code or str(x).startswith(code) or code.startswith(str(x)) for x in (c.details or {}).get("industries") or [])]
    segs = [{"slug": s.slug, "name": s.name, "route": CONTENT_TYPES["segments"].route_for(s)} for s in db.scalars(select(m.Segment).where(public_filter(m.Segment)))
            if any(str(n) == code or code.startswith(str(n)) for n in (s.extra or {}).get("naics") or [])]
    return {"code": ind.code, "title": ind.title, "level": ind.level, "classification_system": ind.classification_system, "description": ind.description,
            "examples": ind.examples, "ancestors": chain, "children": [{"code": c.code, "title": c.title, "description": c.description} for c in children],
            "statistics": stats, "chemicals": chems[:40], "segments": segs, "has_state_data": len(code) <= 5 and any(s["dataset"] == current_sector().business_dataset for s in stats),
            "sources": _sources(db, ind.source_refs or [])}


# ----------------------------------------------------------------------------- atlas (state-level only)
@router.get("/atlas/options", tags=["atlas"])
def atlas_options(db: Db) -> dict:
    dims = [d for d in obs.distinct_dimensions(db) if d["level"] == "state"]
    metrics_ = {x.slug: x for x in db.scalars(select(m.Metric))}
    layers: dict[str, dict] = {}
    for d in dims:
        mt = metrics_[d["metric"]]
        layer = layers.setdefault(d["metric"], {"metric": mt.slug, "name": mt.name, "unit": mt.unit, "domain": mt.domain, "definition": mt.definition,
                                                "limitations": mt.limitations, "periods": set(), "entities": {}})
        layer["periods"].add(d["period"])
        layer["entities"][d["entity_key"]] = d["entity_label"]
    out = []
    for layer in layers.values():
        layer["periods"] = sorted(layer["periods"])
        layer["entities"] = [{"key": k, "label": v} for k, v in sorted(layer["entities"].items())]
        out.append(layer)
    derived = [{"metric": "establishment-change", "name": "Change in establishments between two years", "unit": "percent", "domain": "economic",
                "definition": "Percentage change in CBP establishments between the two selected years, computed by the Atlas from County Business Patterns counts.",
                "limitations": "Computed only where both years are published. Small states can show large percentage swings from small absolute changes.",
                "derived": True}] if "establishments" in layers and len(layers["establishments"]["periods"]) > 1 else []
    return {"layers": sorted(out, key=lambda x: (x["domain"], x["name"])), "derived": derived,
            "geography": "States and the District of Columbia. The Atlas does not publish statistics below state level.",
            "planned_layers": ["Drinking water violations and compliance (SDWIS)", "Assessed condition of rivers and lakes (ATTAINS)", "Drought conditions (U.S. Drought Monitor)", "Lead service line inventories", "Utility finances (Census of Governments)"],
            "default_entity": current_sector().primary_entity}


@router.get("/atlas/data", tags=["atlas"])
def atlas_data(db: Db, metric: str, period: str, entity: str | None = None, base_period: str | None = None) -> dict:
    regions = obs.region_names(db)
    cfg = current_sector()
    entity = entity or cfg.primary_entity
    if metric == "establishment-change":
        if not base_period:
            raise HTTPException(422, "base_period is required for change metrics")
        new = {o.region_code: o for o in obs.fetch(db, metric="establishments", entity_key=entity, period=period, dataset=cfg.business_dataset)}
        old = {o.region_code: o for o in obs.fetch(db, metric="establishments", entity_key=entity, period=base_period, dataset=cfg.business_dataset)}
        if not new:
            raise HTTPException(404, "No data for this selection")
        rows, national, sample = [], None, next(iter(new.values()))
        for code, o in new.items():
            b = old.get(code)
            v = obs.pct_change(o.value, b.value if b else None)
            row = {"code": code, "abbrev": regions[code].abbrev, "name": regions[code].name, "value": None if v is None else round(v, 1),
                   "suppression_status": "none" if v is not None else "not_available", "quality_flag": None,
                   "detail": f"{int(b.value) if b and b.value is not None else 'withheld'} → {int(o.value) if o.value is not None else 'withheld'} establishments"}
            if code == "US":
                national = row
            elif regions[code].level == "state":
                rows.append(row)
        return {"metric": {"slug": metric, "name": f"Change in establishments, {base_period} to {period}", "unit": "percent",
                           "definition": "Computed by the Atlas from County Business Patterns establishment counts.", "limitations": "Only where both years are published."},
                "period": f"{base_period}/{period}", "entity": {"key": entity, "label": sample.entity_label}, "rows": rows, "national": national,
                "provenance": obs.provenance(sample) | {"metric": None}, "derived": True, "diverging": True}
    data = obs.fetch(db, metric=metric, entity_key=entity, period=period)
    if not data:
        raise HTTPException(404, "No data for this selection")
    rows, national = [], None
    for o in data:
        r = regions[o.region_code]
        row = {"code": o.region_code, "abbrev": r.abbrev, "name": r.name, "value": o.value, "suppression_status": o.suppression_status,
               "quality_flag": o.quality_flag, "detail": o.note}
        if r.level == "nation":
            national = row
        elif r.level == "state":
            rows.append(row)
    sample = data[0]
    p = obs.provenance(sample)
    return {"metric": p["metric"], "period": period, "entity": {"key": entity, "label": sample.entity_label}, "rows": rows, "national": national,
            "coverage": sample.coverage, "provenance": p, "derived": False, "diverging": False}


@router.get("/atlas/region/{code}", tags=["atlas"])
def atlas_region(code: str, db: Db) -> dict:
    regions = obs.region_names(db)
    r = regions.get(code)
    if r is None or r.level not in ("state", "nation"):
        raise HTTPException(404, "Unknown region")
    data = obs.fetch(db, region=code)
    by: dict[tuple[str, str], list] = defaultdict(list)
    for o in data:
        by[(o.metric.slug, o.entity_key)].append(o)
    headline, composition, history = [], [], []
    cfg = current_sector()
    for (metric, entity), rows in by.items():
        last = rows[-1]
        if entity in cfg.headline_entities:
            headline.append(obs.full(last, regions))
            if len(rows) > 1:
                history.append({"metric": metric, "name": last.metric.name, "entity_label": last.entity_label, "unit": last.unit, "dataset": last.dataset_version.dataset.slug,
                                "series": [{"period": x.period, "value": x.value, "suppression_status": x.suppression_status} for x in rows]})
        if metric == "pws-active-systems" and entity.startswith("pws:cws:size-"):
            composition.append({"entity_key": entity, "label": last.entity_label, "period": last.period, "value": last.value,
                                "suppression_status": last.suppression_status, "group": "Community water systems by size"})
        elif metric == "water-withdrawals" and entity != "use:total":
            composition.append({"entity_key": entity, "label": last.entity_label, "period": last.period, "value": last.value,
                                "suppression_status": last.suppression_status, "group": "Water withdrawals by use (million gallons per day)"})
    return {"region": {"code": r.code, "abbrev": r.abbrev, "name": r.name, "level": r.level, "census_region": r.census_region},
            "headline": sorted(headline, key=lambda x: (x["metric"]["domain"], x["metric"]["name"])),
            "composition": sorted(composition, key=lambda x: (x["group"], -(x["value"] or 0))), "history": history,
            "note": "Blank cells are withheld or unavailable values, not zeros."}


# ----------------------------------------------------------------------------- knowledge graph
GUIDED_PATHS = [
    {"slug": "source-to-tap", "title": "From source to tap",
     "description": "Follow drinking water from a river or aquifer through treatment and the distribution network to the customer.",
     "keys": ["material:surface-water", "facility:surface-water-intake", "facility:conventional-water-treatment-plant", "chemical:chlorine",
              "facility:treated-water-storage", "facility:transmission-and-distribution-network", "segment:drinking-water"]},
    {"slug": "drain-to-river", "title": "From drain to river",
     "description": "What happens to used water: collection, treatment, residuals and the permit that governs the discharge.",
     "keys": ["facility:wastewater-collection-system", "facility:lift-station", "facility:wastewater-treatment-plant", "facility:biosolids-processing-facility",
              "regulation:npdes-program", "regulation:clean-water-act", "segment:wastewater"]},
    {"slug": "defending-the-control-room", "title": "Defending the control room",
     "description": "Follow one threat category to the controls that address it and the guidance behind them.",
     "keys": ["threat:ransomware", "control:backup-and-restore", "control:network-segmentation", "control:it-ot-dmz", "regulation:nist-sp-800-82",
              "regulation:isa-iec-62443", "technology:scada"]},
    {"slug": "learning-from-incidents", "title": "Learning from incidents",
     "description": "From a documented public inquiry to the water-safety practices it reinforced.",
     "keys": ["incident:walkerton-2000", "safety:multiple-barrier-approach", "safety:disinfection-and-ct", "safety:operator-certification",
              "regulation:safe-drinking-water-act", "org:epa"]},
    {"slug": "water-and-power", "title": "Water needs power, power needs water",
     "description": "The best-known cross-sector dependency, from the grid to the pump station and back.",
     "keys": ["sector:energy", "material:electricity", "facility:pumping-and-booster-station", "guidance:backup-power-resilience",
              "incident:texas-winter-storm-2021", "sector:water-and-wastewater"]},
]


def _graph_payload(db, nodes: list[m.KnowledgeGraphNode], edges: list[m.KnowledgeGraphEdge]) -> dict:
    keys = {n.key for n in nodes}
    return {
        "nodes": [{"key": n.key, "type": n.type, "label": n.label, "route": n.route, "classification": n.classification} for n in nodes],
        "edges": [{"id": e.id, "source": e.source_key, "target": e.target_key, "rel": e.rel_type, "confidence": e.confidence,
                   "verification_status": e.verification_status} for e in edges if e.source_key in keys and e.target_key in keys],
    }


@router.get("/graph", tags=["knowledge graph"])
def graph(db: Db, types: str | None = None, rels: str | None = None, q: str | None = None, center: str | None = None,
          depth: int = Query(1, ge=1, le=2), path: str | None = None, limit: int = Query(350, ge=10, le=1500)) -> dict:
    all_nodes = list(db.scalars(select(m.KnowledgeGraphNode).where(public_filter(m.KnowledgeGraphNode))))
    all_edges = list(db.scalars(select(m.KnowledgeGraphEdge).where(public_filter(m.KnowledgeGraphEdge))))
    meta = {"types": dict(Counter(n.type for n in all_nodes)), "rels": dict(Counter(e.rel_type for e in all_edges)),
            "total_nodes": len(all_nodes), "total_edges": len(all_edges),
            "guided_paths": [{k: p[k] for k in ("slug", "title", "description")} for p in GUIDED_PATHS]}
    by_key = {n.key: n for n in all_nodes}
    type_set = set(types.split(",")) if types else None
    rel_set = set(rels.split(",")) if rels else None
    edges = [e for e in all_edges if not rel_set or e.rel_type in rel_set]
    adj: dict[str, list[m.KnowledgeGraphEdge]] = defaultdict(list)
    for e in edges:
        adj[e.source_key].append(e); adj[e.target_key].append(e)

    highlight: list[str] = []
    if path:
        gp = next((p for p in GUIDED_PATHS if p["slug"] == path), None)
        if gp is None:
            raise HTTPException(404, "Unknown guided path")
        highlight = [k for k in gp["keys"] if k in by_key]
        keep = set(highlight)
        for k in highlight:
            for e in adj[k]:
                other = e.target_key if e.source_key == k else e.source_key
                if by_key[other].type not in ("Source", "Dataset"):
                    keep.add(other)
                if len(keep) > 90:
                    break
    elif center:
        if center not in by_key:
            raise HTTPException(404, "Unknown node")
        keep, frontier = {center}, {center}
        for _ in range(depth):
            nxt = set()
            for k in frontier:
                for e in adj[k]:
                    other = e.target_key if e.source_key == k else e.source_key
                    if not type_set or by_key[other].type in type_set:
                        nxt.add(other)
            frontier = nxt - keep
            keep |= nxt
    else:
        cand = [n for n in all_nodes if (not type_set or n.type in type_set)]
        if not type_set:
            cand = [n for n in cand if n.type not in ("Source", "Dataset")]  # provenance nodes are opt-in to keep the default view legible
        if q:
            ql = q.lower()
            cand = [n for n in cand if ql in n.label.lower() or ql in n.key]
        keep = {n.key for n in cand}
    nodes = [by_key[k] for k in keep]
    truncated = len(nodes) > limit
    if truncated:
        deg = Counter()
        for e in edges:
            if e.source_key in keep and e.target_key in keep:
                deg[e.source_key] += 1; deg[e.target_key] += 1
        must = set(highlight) | ({center} if center else set())
        nodes = sorted(nodes, key=lambda n: (n.key not in must, -deg[n.key]))[:limit]
    return _graph_payload(db, nodes, edges) | {"meta": meta, "truncated": truncated, "highlight": highlight,
                                              "path": next((p for p in GUIDED_PATHS if p["slug"] == path), None) if path else None}


@router.get("/graph/node", tags=["knowledge graph"])
def graph_node(key: str, db: Db) -> dict:
    n = db.scalar(select(m.KnowledgeGraphNode).where(m.KnowledgeGraphNode.key == key, public_filter(m.KnowledgeGraphNode)))
    if n is None:
        raise HTTPException(404, "Unknown node")
    edges = list(db.scalars(select(m.KnowledgeGraphEdge).where(or_(m.KnowledgeGraphEdge.source_key == key, m.KnowledgeGraphEdge.target_key == key),
                                                               public_filter(m.KnowledgeGraphEdge))))
    others = _node_lookup(db, [e.target_key if e.source_key == key else e.source_key for e in edges])
    rels = []
    for e in edges:
        other = others.get(e.target_key if e.source_key == key else e.source_key)
        if other is None:
            continue
        rels.append({"id": e.id, "rel": e.rel_type, "direction": "out" if e.source_key == key else "in",
                     "other": {"key": other.key, "label": other.label, "type": other.type, "route": other.route},
                     "source_identifier": e.source_slug, "citation_url": e.citation_url, "evidence": e.evidence, "confidence": e.confidence,
                     "valid_from": e.valid_from, "valid_to": e.valid_to, "publication_date": e.publication_date,
                     "review_date": e.review_date.isoformat() if e.review_date else None, "verification_status": e.verification_status,
                     "disclosure_classification": e.classification})
    return {"key": n.key, "type": n.type, "label": n.label, "summary": n.summary, "route": n.route, "classification": n.classification, "relationships": rels}


@router.get("/graph/export", tags=["knowledge graph"])
def graph_export(db: Db, types: str | None = None, rels: str | None = None) -> Response:
    """Export of the approved public graph (published nodes and edges only) with edge provenance."""
    import json
    type_set = set(types.split(",")) if types else None
    rel_set = set(rels.split(",")) if rels else None
    nodes = [n for n in db.scalars(select(m.KnowledgeGraphNode).where(public_filter(m.KnowledgeGraphNode))) if not type_set or n.type in type_set]
    keys = {n.key for n in nodes}
    edges = [e for e in db.scalars(select(m.KnowledgeGraphEdge).where(public_filter(m.KnowledgeGraphEdge)))
             if e.source_key in keys and e.target_key in keys and (not rel_set or e.rel_type in rel_set)]
    payload = {"title": f"{current_sector().product_name} - public knowledge graph", "sector": current_sector().slug, "publisher": "Applied Insight",
               "notice": "Sector-, industry- and concept-level entities only. Contains no facility-level data.",
               "nodes": [{"key": n.key, "type": n.type, "label": n.label, "summary": n.summary} for n in nodes],
               "edges": [{"source": e.source_key, "target": e.target_key, "type": e.rel_type, "source_identifier": e.source_slug, "citation_url": e.citation_url,
                          "evidence": e.evidence, "confidence": e.confidence, "verification_status": e.verification_status,
                          "review_date": e.review_date.isoformat() if e.review_date else None} for e in edges]}
    return Response(json.dumps(scrub(payload), indent=1), media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="atlas-knowledge-graph.json"'})


# ----------------------------------------------------------------------------- relationships
@router.get("/cross-sector", tags=["relationships"])
def cross_sector(db: Db) -> dict:
    sectors = list(db.scalars(select(m.Sector).order_by(m.Sector.number)))
    rels = list(db.scalars(select(m.IndustryRelationship).where(m.IndustryRelationship.kind == "cross_sector", public_filter(m.IndustryRelationship)).order_by(m.IndustryRelationship.id)))
    by: dict[str, dict] = {}
    for r in rels:
        slug = r.details.get("sector")
        e = by.setdefault(slug, {"flows": [], "profile": {}, "confidence": r.confidence, "evidence_status": r.evidence_status, "sources": _sources(db, r.source_refs or [])})
        e["flows"].append({"from": r.from_key.split(":")[1], "to": r.to_key.split(":")[1], "from_label": r.from_label, "to_label": r.to_label,
                           "type": r.rel_type, "exchanged": r.exchanged, "description": r.description,
                           "direction": "to_sector" if r.to_key == f"sector:{current_sector().slug}" else "from_sector"})
        if r.details.get("profile"):
            prof = dict(r.details["profile"])
            prof["public_research"] = _sources(db, prof.get("public_research") or [])
            e["profile"] = prof
    return {"sectors": [{"slug": s.slug, "name": s.name, "number": s.number, "srma": s.srma, "is_primary": s.is_primary, **by.get(s.slug, {"flows": []})} for s in sectors],
            "note": "Sector-level relationships only. The Atlas does not describe dependency chains of specific facilities.",
            "sources": _sources(db, ["cisa-sectors", "cisa-water-sector"])}


@router.get("/supply-chain", tags=["relationships"])
def supply_chain(db: Db) -> dict:
    rows = list(db.scalars(select(m.IndustryRelationship).where(m.IndustryRelationship.kind.in_(("supply_chain", "supply_chain_node")), public_filter(m.IndustryRelationship)).order_by(m.IndustryRelationship.id)))
    nodes = [{"key": r.from_key, "label": r.from_label, "layer": r.details.get("layer"), "description": r.description} for r in rows if r.kind == "supply_chain_node"]
    links = [{"from": r.from_key, "to": r.to_key, "from_label": r.from_label, "to_label": r.to_label, "exchanged": r.exchanged, "description": r.description,
              "confidence": r.confidence, "evidence_status": r.evidence_status, "sources": _sources(db, r.source_refs or [])} for r in rows if r.kind == "supply_chain"]
    strategies = [{"slug": g.slug, "name": g.name, "summary": g.summary, "details": g.details}
                  for g in db.scalars(select(m.GuidanceTopic).where(m.GuidanceTopic.category == "Supply chain strategy", public_filter(m.GuidanceTopic)))]
    return {"nodes": nodes, "links": links, "strategies": strategies,
            "note": "Category-level relationships only. Link widths in diagrams are uniform: no quantities are implied. Confidence and evidence status are shown for each link.",
            "quantitative_status": "No quantities are attached to links: input-output accounts and procurement volumes are not ingested."}


# ----------------------------------------------------------------------------- search, data registry, research, route resolution
@router.get("/search", tags=["search"])
def search(db: Db, q: str = Query(..., min_length=1, max_length=120), limit: int = Query(20, ge=1, le=50), types: str | None = None) -> dict:
    hits = get_index(db).search(q, limit=limit, types=set(types.split(",")) if types else None)
    return {"query": q, "count": len(hits), "results": [{"key": d.key, "type": d.type, "type_label": d.type_label, "title": d.title,
                                                         "summary": d.summary[:260], "route": d.route, "score": round(s, 4)} for d, s in hits]}


@router.get("/data/registry", tags=["data"])
def registry(db: Db) -> dict:
    datasets = []
    for ds in db.scalars(select(m.Dataset).order_by(m.Dataset.name)):
        versions = [{"id": v.id, "label": v.version_label, "retrieved_at": v.retrieved_at.isoformat(), "last_verified": v.verified_at.isoformat() if v.verified_at else None,
                     "row_count": v.row_count, "source_urls": (v.source_url or "").split("\n") if v.source_url else [], "snapshot_path": v.snapshot_path,
                     "quality": {k: v.quality_report.get(k) for k in ("rows_read", "rows_valid", "rows_rejected", "rejections", "missing_values", "notes") if k in (v.quality_report or {})}}
                    for v in ds.versions if v.status == "published" and v.classification != "rejected"]
        datasets.append({"slug": ds.slug, "name": ds.name, "description": ds.description, "methodology": ds.methodology, "limitations": ds.limitations,
                         "coverage": ds.coverage, "update_frequency": ds.update_frequency, "source": ds.source.slug, "versions": versions, "loaded": bool(versions)})
    used = Counter()
    for ct in CONTENT_TYPES.values():
        for refs in db.scalars(select(ct.model.source_refs).where(public_filter(ct.model))):
            used.update(refs or [])
    sources = [{"slug": s.slug, "name": s.name, "publisher": s.publisher, "url": s.url or None, "license": s.license, "access_method": s.access_method,
                "notes": s.notes, "content_records_citing": used.get(s.slug, 0), "datasets": [d["slug"] for d in datasets if d["source"] == s.slug]}
               for s in db.scalars(select(m.Source).order_by(m.Source.publisher, m.Source.name))]
    jobs = [{"id": j.id, "adapter": j.adapter, "dataset": j.dataset_slug, "status": j.status, "started_at": j.started_at.isoformat(),
             "rows_read": j.rows_read, "rows_loaded": j.rows_loaded, "rows_rejected": j.rows_rejected}
            for j in db.scalars(select(m.IngestionJob).order_by(m.IngestionJob.id.desc()).limit(25))]
    return {"sources": sources, "datasets": datasets, "ingestion_jobs": jobs,
            "pipeline": ["Source discovery", "Ingestion", "Validation", "Normalization", "Aggregation", "Disclosure review", "Entity resolution", "Storage", "Review", "Publication"],
            "classifications": ["public_educational", "public_statistical", "synthetic", "private_organizational", "restricted", "rejected"],
            "workflow": ["draft", "validated", "reviewed", "approved", "published", "archived"],
            "disclosure": {"min_cell_size": get_settings().min_cell_size, "finest_geography": "state"}}


@router.get("/research", tags=["research"])
def research(db: Db, q: str | None = None, theme: str | None = None, year_from: int | None = None, open_access: bool | None = None,
             limit: int = Query(60, ge=1, le=200)) -> dict:
    query = select(m.ResearchPublication).where(public_filter(m.ResearchPublication))
    if theme:
        query = query.where(m.ResearchPublication.theme == theme)
    if year_from:
        query = query.where(m.ResearchPublication.year >= year_from)
    if open_access is not None:
        query = query.where(m.ResearchPublication.is_open_access.is_(open_access))
    if q:
        like = f"%{q.lower()}%"
        query = query.where(or_(func.lower(m.ResearchPublication.title).like(like), m.ResearchPublication.openalex_id == q))
    rows = list(db.scalars(query.order_by(m.ResearchPublication.cited_by_count.desc()).limit(limit)))
    themes = Counter(db.scalars(select(m.ResearchPublication.theme).where(public_filter(m.ResearchPublication))))
    retrieved = db.scalar(select(func.max(m.ResearchPublication.retrieved_at)))
    return {"count": len(rows), "themes": [{"name": k, "count": v} for k, v in themes.items() if k], "retrieved_at": retrieved.isoformat() if retrieved else None,
            "items": [{"id": p.openalex_id, "title": p.title, "year": p.year, "venue": p.venue, "authors": p.authors, "cited_by_count": p.cited_by_count,
                       "topics": p.topics, "is_open_access": p.is_open_access, "url": p.url, "doi": p.doi, "theme": p.theme,
                       "openalex_url": f"https://openalex.org/{p.openalex_id}"} for p in rows],
            "sources": _sources(db, ["openalex"]),
            "note": "Bibliographic metadata from OpenAlex, selected by fixed search queries and ranked by citations. Inclusion is automated and is not an endorsement."}


@router.get("/resolve", tags=["search"])
def resolve(db: Db, paths: str = Query(..., max_length=4000)) -> dict:
    """Resolve application paths to public titles and summaries (used by collections and briefs)."""
    wanted = [p.strip() for p in paths.split(",") if p.strip()][:40]
    nodes = {n.route: n for n in db.scalars(select(m.KnowledgeGraphNode).where(m.KnowledgeGraphNode.route.in_(wanted), public_filter(m.KnowledgeGraphNode)))}
    out = []
    for p in wanted:
        n = nodes.get(p)
        item: dict[str, Any] = {"path": p, "found": n is not None}
        if n is not None:
            item.update(title=n.label, type=n.type, summary=n.summary)
            prefix, _, slug = n.key.partition(":")
            ct = PREFIX_TO_TYPE.get(prefix)
            if ct is not None:
                rec = db.scalar(select(ct.model).where(ct.model.slug == slug, public_filter(ct.model)))
                if rec is not None:
                    item["sources"] = _sources(db, rec.source_refs or [])
        out.append(item)
    return {"items": out}


_ = parse_related  # re-exported for tests
