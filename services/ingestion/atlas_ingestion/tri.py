"""EPA Toxics Release Inventory: surface-water discharges and transfers to publicly owned treatment works.

The Basic Data File is facility-level. This adapter aggregates in memory and stores ONLY state and
national totals. Facility names, identifiers, addresses and coordinates are never written anywhere.
State cells built from fewer than `min_cell_size` reporting facilities are suppressed by the platform.

One view is produced: all TRI-reporting industries (what industry sends to rivers and to sewers).
"""
from __future__ import annotations

import csv
from collections import defaultdict
from datetime import date
from pathlib import Path

from sector_core.settings import get_settings

from .core import ObservationRecord, Snapshot, download, http_client, sha256_file
from .regions import ABBREV_TO_FIPS

URL = "https://data.epa.gov/efservice/downloads/tri/mv_tri_basic_download/{year}_US/csv"
# metric -> column-name prefixes (the file prefixes each header with an ordinal, e.g. "54. 5.3 - WATER")
COLUMNS = {
    "tri-water-releases": ["5.3 - WATER"],
    "tri-potw-transfers": ["POTW - TOTAL TRANSFERS"],
}
# Only the all-industry view is published. A separate view of facilities coded NAICS 2213 was evaluated and
# dropped: it rests on three or four facilities nationally, too few to publish without pointing at them.
GROUPS = {"all": ("tri:all-industries", "All TRI-reporting industries")}


def _strip(header: str) -> str:
    head, _, tail = header.partition(". ")
    return tail.strip() if head.strip().isdigit() else header.strip()


def aggregate_tri(rows, year: int, min_cell: int) -> list[ObservationRecord]:
    """Aggregate facility-chemical rows (dicts keyed by stripped header) to state/national totals."""
    sums: dict[tuple[str, str], dict[str, float]] = defaultdict(lambda: defaultdict(float))
    facilities: dict[tuple[str, str], set[str]] = defaultdict(set)
    for row in rows:
        fips = ABBREV_TO_FIPS.get((row.get("ST") or "").strip())
        if (row.get("UNIT OF MEASURE") or "").strip().lower().startswith("gram"):
            continue  # dioxins are reported in grams; excluded from pound totals
        values: dict[str, float] = {}
        for metric, cols in COLUMNS.items():
            for col in cols:
                v = (row.get(col) or "").strip()
                if v:
                    try:
                        values[metric] = values.get(metric, 0.0) + float(v)
                    except ValueError:
                        pass
        if not any(values.values()):
            continue  # this form reports no discharge to water and no transfer to a treatment works
        for region in filter(None, ("US", fips)):
            for code in ("all",):
                if code is None or (region != "US" and code != "all"):
                    continue  # the utility-industry view is published at national level only
                cell = (region, code)
                facilities[cell].add(row.get("TRIFD") or "")
                for metric, v in values.items():
                    sums[cell][metric] += v
    cov = (f"TRI reporting year {year}; forms reporting a surface-water discharge or a transfer to a publicly owned treatment works; "
           "chemicals reported in pounds")
    out: list[ObservationRecord] = []
    for region in ["US", *sorted(ABBREV_TO_FIPS.values())]:
        for code, (key, label) in GROUPS.items():
            if region != "US" and code != "all":
                continue
            cell = (region, code)
            n = len(facilities.get(cell, ()))
            ok = n >= min_cell
            common = dict(entity_type="industry", entity_key=key, entity_label=label, region_code=region, period=str(year),
                          coverage=cov + "; all industries")
            if n == 0:
                out.append(ObservationRecord(metric="tri-water-reporting-facilities", unit="facilities", value=0, **common))
            else:
                out.append(ObservationRecord(metric="tri-water-reporting-facilities", unit="facilities", value=float(n) if ok else None,
                                             suppression_status="none" if ok else "suppressed_by_platform", **common))
            for metric in COLUMNS:
                if n == 0:
                    out.append(ObservationRecord(metric=metric, unit="pounds", value=0, note="No reporting facilities in this cell.", **common))
                else:
                    out.append(ObservationRecord(
                        metric=metric, unit="pounds", value=round(sums[cell][metric], 1) if ok else None,
                        suppression_status="none" if ok else "suppressed_by_platform",
                        note=None if ok else f"Suppressed by the Atlas: fewer than {min_cell} reporting facilities.", **common))
    return out


def read_rows(path: Path):
    with path.open(newline="", encoding="latin-1") as fh:
        reader = csv.reader(fh)
        header = [_strip(h) for h in next(reader)]
        for values in reader:
            yield dict(zip(header, values))


def fetch(years: tuple[int, ...] = (2019, 2020, 2021, 2022, 2023)) -> Snapshot:
    snap = Snapshot(dataset="epa-tri-water", adapter="tri", version_label=date.today().isoformat(), retrieved_at=date.today())
    min_cell = get_settings().min_cell_size
    with http_client(600) as client:
        for year in years:
            url = URL.format(year=year)
            path = download(client, url, get_settings().raw_dir / "tri" / f"tri_{year}_us.csv")
            snap.source_urls.append(url)
            snap.raw_checksums[path.name] = sha256_file(path)
            snap.records.extend(aggregate_tri(read_rows(path), year, min_cell))
    snap.notes.append("Facility-level rows aggregated to state/national totals in memory; no facility attributes stored. "
                      f"State cells with fewer than {min_cell} reporting facilities suppressed by the platform.")
    return snap
