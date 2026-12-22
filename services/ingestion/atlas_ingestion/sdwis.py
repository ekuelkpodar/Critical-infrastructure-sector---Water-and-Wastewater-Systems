"""EPA SDWIS Federal inventory of public water systems, aggregated to state and nation.

The Envirofacts WATER_SYSTEM table is system-level and includes names, addresses and contact details.
This adapter reads it page by page, keeps five coded attributes per row in memory, and stores ONLY
state and national counts and population totals. No system identifier, name, address, contact or
location is ever written to disk, to the snapshot or to the database.
State cells built from fewer than `min_cell_size` systems are suppressed by the platform.
"""
from __future__ import annotations

import csv
import io
from collections import defaultdict
from collections.abc import Iterable
from datetime import date

from sector_core.settings import get_settings

from .core import ObservationRecord, RateLimiter, Snapshot, http_client, request_with_retry
from .regions import ABBREV_TO_FIPS

URL = "https://data.epa.gov/efservice/WATER_SYSTEM/PWS_ACTIVITY_CODE/A/rows/{start}:{end}/CSV"
PAGE = 10000
KEEP = ("primacy_agency_code", "pws_type_code", "primary_source_code", "owner_type_code", "population_served_count")

TYPES = {"CWS": ("pws:cws", "Community water systems"),
         "NTNCWS": ("pws:ntncws", "Non-transient non-community water systems"),
         "TNCWS": ("pws:tncws", "Transient non-community water systems")}
# EPA groups ground water under the direct influence of surface water (GU) with surface water.
SOURCES = {"GW": "groundwater", "GWP": "groundwater", "SW": "surface-water", "SWP": "surface-water", "GU": "surface-water", "GUP": "surface-water"}
SOURCE_LABEL = {"groundwater": "Community water systems - primary source ground water",
                "surface-water": "Community water systems - primary source surface water (including purchased and ground water under the influence of surface water)"}
OWNERS = {"L": ("owner-local-government", "Community water systems - local government owned"),
          "P": ("owner-private", "Community water systems - privately owned"),
          "M": ("owner-public-private", "Community water systems - mixed public/private ownership"),
          "F": ("owner-federal", "Community water systems - federal government owned"),
          "S": ("owner-state", "Community water systems - state government owned"),
          "N": ("owner-tribal", "Community water systems - Native American owned")}
# EPA's five system-size categories by population served.
SIZES = ((500, "size-very-small", "Community water systems - very small (500 or fewer people)"),
         (3300, "size-small", "Community water systems - small (501 to 3,300 people)"),
         (10000, "size-medium", "Community water systems - medium (3,301 to 10,000 people)"),
         (100000, "size-large", "Community water systems - large (10,001 to 100,000 people)"),
         (float("inf"), "size-very-large", "Community water systems - very large (more than 100,000 people)"))


# Breakdowns whose cells add up to a published total (all systems by type; community water systems by size, owner, source).
BREAKDOWNS = (tuple(k for k, _ in TYPES.values()),
              tuple(f"pws:cws:{k}" for _, k, _ in SIZES),
              tuple(f"pws:cws:{k}" for k, _ in OWNERS.values()),
              tuple(f"pws:cws:{k}" for k in SOURCE_LABEL))


def size_category(population: float) -> tuple[str, str]:
    for limit, key, label in SIZES:
        if population <= limit:
            return key, label
    raise AssertionError("unreachable")


def entity_labels() -> dict[str, str]:
    out = {"pws:all": "All public water systems"} | {k: v for k, v in TYPES.values()}
    out |= {f"pws:cws:{k}": v for k, v in SOURCE_LABEL.items()}
    out |= {f"pws:cws:{k}": v for k, v in OWNERS.values()}
    out |= {f"pws:cws:{k}": v for _, k, v in SIZES}
    return out


def aggregate_sdwis(rows: Iterable[dict], period: str, min_cell: int) -> list[ObservationRecord]:
    """Aggregate system rows (only the KEEP columns are read) to state and national cells. Pure function."""
    count: dict[tuple[str, str], int] = defaultdict(int)
    pop: dict[tuple[str, str], float] = defaultdict(float)
    for row in rows:
        t = (row.get("pws_type_code") or "").strip().upper()
        if t not in TYPES:
            continue
        try:
            p = float((row.get("population_served_count") or "0").strip() or 0)
        except ValueError:
            p = 0.0
        fips = ABBREV_TO_FIPS.get((row.get("primacy_agency_code") or "").strip().upper())
        keys = ["pws:all", TYPES[t][0]]
        if t == "CWS":
            src = SOURCES.get((row.get("primary_source_code") or "").strip().upper())
            if src:
                keys.append(f"pws:cws:{src}")
            own = OWNERS.get((row.get("owner_type_code") or "").strip().upper())
            if own:
                keys.append(f"pws:cws:{own[0]}")
            keys.append(f"pws:cws:{size_category(p)[0]}")
        for region in filter(None, ("US", fips)):
            for k in keys:
                count[(region, k)] += 1
                pop[(region, k)] += p
    labels = entity_labels()
    cov = (f"Active public water systems in SDWIS Federal as retrieved in {period}; an inventory snapshot, not an annual average. "
           "State = primacy agency. The U.S. total also includes territories and systems under EPA or tribal primacy.")
    pop_note = ("Sum of the population each system reports serving. People served by more than one system (for example at home and at "
                "work or school) are counted more than once, most of all in the non-community categories.")
    out: list[ObservationRecord] = []
    for region in ["US", *sorted(ABBREV_TO_FIPS.values())]:
        n_of = {key: count.get((region, key), 0) for key in labels}
        small = set() if region == "US" else {k for k, n in n_of.items() if 0 < n < min_cell}
        hidden = set(small)
        # Complementary suppression: where one cell of a breakdown is withheld and its total is published, the withheld
        # count and population would fall out by subtraction, so the next smallest cell of that breakdown is withheld too.
        for children in BREAKDOWNS:
            if len(hidden.intersection(children)) == 1:
                rest = sorted((n_of[k], k) for k in children if n_of[k] > 0 and k not in hidden)
                if rest:
                    hidden.add(rest[0][1])
        if "pws:cws" in hidden:
            hidden.update(k for k in labels if k.startswith("pws:cws:") and n_of[k] > 0)
        for key, label in labels.items():
            n = n_of[key]
            ok = key not in hidden
            common = dict(entity_type="system_category", entity_key=key, entity_label=label, region_code=region, period=period, coverage=cov)
            why = (f"Suppressed by the Atlas: fewer than {min_cell} systems in this cell." if key in small else
                   f"Suppressed by the Atlas so that a cell with fewer than {min_cell} systems cannot be worked out by subtraction.")
            sup = dict(value=None, suppression_status="suppressed_by_platform", note=why)
            out.append(ObservationRecord(metric="pws-active-systems", unit="systems", **common, **(dict(value=float(n)) if ok else sup)))
            out.append(ObservationRecord(metric="pws-population-served", unit="people", **common,
                                         **(dict(value=float(round(pop.get((region, key), 0.0))), note=pop_note if n else "No systems in this cell.") if ok else sup)))
    return out


def iter_rows(client, limiter: RateLimiter, urls: list[str]):
    """Yield dicts holding only the KEEP columns. Raw pages are held in memory and never written to disk."""
    start = 0
    while True:
        url = URL.format(start=start, end=start + PAGE - 1)
        limiter.wait()
        text = request_with_retry(client, "GET", url, retries=4, backoff=5.0).text
        urls.append(url)
        reader = csv.DictReader(io.StringIO(text))
        n = 0
        for row in reader:
            n += 1
            yield {k: row.get(k) for k in KEEP}
        if n < PAGE:
            return
        start += PAGE


def fetch() -> Snapshot:
    today = date.today()
    snap = Snapshot(dataset="epa-sdwis-inventory", adapter="sdwis", version_label=today.isoformat(), retrieved_at=today)
    with http_client(300) as client:
        rows = list(iter_rows(client, RateLimiter(1), snap.source_urls))
    snap.records = aggregate_sdwis(rows, str(today.year), get_settings().min_cell_size)
    snap.extra["systems_read"] = len(rows)
    snap.notes.append(f"{len(rows)} active system rows read from Envirofacts and aggregated in memory to state and national cells; "
                      "no system-level attribute (identifier, name, address, contact, location) was stored.")
    snap.notes.append(f"State cells with fewer than {get_settings().min_cell_size} systems suppressed by the platform, plus one further cell wherever a single suppressed cell could be worked out by subtraction.")
    return snap
