"""BLS Public Data API (keyless): consumer prices for water and sewer service and employment in water utilities."""
from __future__ import annotations

from datetime import date

from .core import ObservationRecord, Snapshot, http_client, request_with_retry

API = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
# series id -> (metric, entity_key, label, unit, scale)
SERIES = {
    "CUUR0000SEHG01": ("consumer-price-index", "cpi:water-and-sewerage", "Water and sewerage maintenance", "index", 1),
    "CUUR0000SEHG": ("consumer-price-index", "cpi:water-sewer-trash", "Water and sewer and trash collection services", "index", 1),
    "CUUR0000SA0": ("consumer-price-index", "cpi:all-items", "All items", "index", 1),
    "CES4422130001": ("employment", "naics:2213", "Water, sewage and other systems", "employees", 1000),
}
COVERAGE = {"CU": ", CPI for All Urban Consumers, U.S. city average, not seasonally adjusted",
            "CE": ", seasonally adjusted, all employees, private sector"}


def parse_bls(payload: dict) -> tuple[list[ObservationRecord], list[str]]:
    records: list[ObservationRecord] = []
    notes: list[str] = [str(x) for x in payload.get("message", [])]
    for series in payload.get("Results", {}).get("series", []):
        sid = series["seriesID"]
        if sid not in SERIES:
            continue
        metric, key, label, unit, scale = SERIES[sid]
        if not series.get("data"):
            notes.append(f"{sid}: no data returned")
        for d in series.get("data", []):
            if not d["period"].startswith("M") or d["period"] == "M13":
                continue
            raw = d["value"].strip()
            codes = [f.get("code") for f in d.get("footnotes", []) if f and f.get("code")]
            texts = [f.get("text", "") for f in d.get("footnotes", []) if f and f.get("text")]
            missing = raw in ("", "-")
            is_ces = sid.startswith("CES")
            records.append(ObservationRecord(
                metric=metric, entity_type="industry" if is_ces else "series", entity_key=key, entity_label=label, region_code="US",
                period=f"{d['year']}-{d['period'][1:]}", period_type="month", unit=unit,
                value=None if missing else float(raw) * scale,
                suppression_status="not_available" if missing else "none",
                quality_flag=("; ".join(texts)[:60] or None) if codes else None,
                coverage=f"BLS series {sid}" + COVERAGE[sid[:2]],
                verification_status="verified"))
    return records, notes


def fetch(start_year: int | None = None, end_year: int | None = None) -> Snapshot:
    end_year = end_year or date.today().year
    start_year = start_year or end_year - 9  # API v1 returns at most ten years per request
    snap = Snapshot(dataset="bls-water-series", adapter="bls", version_label=date.today().isoformat(), retrieved_at=date.today(),
                    source_urls=[API + sid for sid in SERIES])
    with http_client(60) as client:
        r = request_with_retry(client, "POST", API, json={"seriesid": list(SERIES), "startyear": str(start_year), "endyear": str(end_year)})
        payload = r.json()
    if payload.get("status") != "REQUEST_SUCCEEDED":
        raise RuntimeError(f"BLS API did not succeed: {payload.get('status')} {payload.get('message')}")
    snap.records, snap.notes = parse_bls(payload)
    snap.notes.append("Employment (CES) converted from thousands to persons; CES covers private-sector employers only. Index series are stored as published.")
    return snap
