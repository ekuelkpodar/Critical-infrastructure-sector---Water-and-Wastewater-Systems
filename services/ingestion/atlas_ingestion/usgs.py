"""USGS Estimated Use of Water in the United States, 2015: county estimates summed to state and nation.

County rows are aggregated in memory; only state and national totals are stored.
"""
from __future__ import annotations

import csv
import io
from collections import defaultdict
from datetime import date

from sector_core.settings import get_settings

from .core import ObservationRecord, Snapshot, download, http_client, sha256_file
from .regions import ABBREV_TO_FIPS

ITEM = "https://www.sciencebase.gov/catalog/item/5af3311be4b0da30c1b245d8"
URL = "https://www.sciencebase.gov/catalog/file/get/5af3311be4b0da30c1b245d8?f=__disk__eb%2F74%2Feb%2Feb74ebb41169c76aaf374990bd5a71cac82604c1"
YEAR = "2015"
MGD = "million gallons per day"
# column -> (metric, entity key, label, unit, scale)
COLUMNS = {
    "TO-Wtotl": ("water-withdrawals", "use:total", "All categories", MGD, 1),
    "PS-Wtotl": ("water-withdrawals", "use:public-supply", "Public supply", MGD, 1),
    "DO-WFrTo": ("water-withdrawals", "use:domestic-self-supplied", "Self-supplied domestic", MGD, 1),
    "IN-Wtotl": ("water-withdrawals", "use:industrial", "Self-supplied industrial", MGD, 1),
    "IR-WFrTo": ("water-withdrawals", "use:irrigation", "Irrigation", MGD, 1),
    "LI-WFrTo": ("water-withdrawals", "use:livestock", "Livestock", MGD, 1),
    "AQ-Wtotl": ("water-withdrawals", "use:aquaculture", "Aquaculture", MGD, 1),
    "MI-Wtotl": ("water-withdrawals", "use:mining", "Mining", MGD, 1),
    "PT-Wtotl": ("water-withdrawals", "use:thermoelectric", "Thermoelectric power", MGD, 1),
    "TO-WGWTo": ("water-withdrawals-by-source", "source:groundwater", "Ground water (fresh and saline), all categories", MGD, 1),
    "TO-WSWTo": ("water-withdrawals-by-source", "source:surface-water", "Surface water (fresh and saline), all categories", MGD, 1),
    "PS-WGWTo": ("water-withdrawals-by-source", "source:public-supply-groundwater", "Ground water, public supply", MGD, 1),
    "PS-WSWTo": ("water-withdrawals-by-source", "source:public-supply-surface-water", "Surface water, public supply", MGD, 1),
    "DO-PSDel": ("public-supply-domestic-deliveries", "use:public-supply-domestic", "Public-supply deliveries to domestic use", MGD, 1),
    "PS-TOPop": ("population-served-public-supply", "use:public-supply", "Population served by public supply", "people", 1000),
    "DO-SSPop": ("population-self-supplied", "use:domestic-self-supplied", "Self-supplied domestic population", "people", 1000),
    "TP-TotPop": ("population-total", "use:total", "Total population", "people", 1000),
}
COVERAGE = ("USGS Estimated Use of Water in the United States, 2015 (data release version 2.0); county estimates summed by the Atlas. "
            "Withdrawals, not consumptive use. The U.S. total includes Puerto Rico and the U.S. Virgin Islands.")


def aggregate_usgs(text: str) -> list[ObservationRecord]:
    """Sum county rows to state and national totals (pure function). `text` is the published CSV."""
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("STATE,"))
    reader = csv.DictReader(io.StringIO("\n".join(lines[start:])))
    reader.fieldnames = [f.strip() for f in (reader.fieldnames or [])]
    sums: dict[tuple[str, str], float] = defaultdict(float)
    missing: dict[tuple[str, str], int] = defaultdict(int)
    counties: dict[str, int] = defaultdict(int)
    for row in reader:
        if (row.get("YEAR") or "").strip() != YEAR:
            continue
        fips = ABBREV_TO_FIPS.get((row.get("STATE") or "").strip())
        for region in filter(None, ("US", fips)):
            counties[region] += 1
            for col in COLUMNS:
                raw = (row.get(col) or "").strip()
                try:
                    sums[(region, col)] += float(raw)
                except ValueError:
                    missing[(region, col)] += 1
    out: list[ObservationRecord] = []
    for region in ["US", *sorted(ABBREV_TO_FIPS.values())]:
        if not counties.get(region):
            continue
        for col, (metric, key, label, unit, scale) in COLUMNS.items():
            miss = missing.get((region, col), 0)
            all_missing = miss == counties[region]
            out.append(ObservationRecord(
                metric=metric, entity_type="water_use_category", entity_key=key, entity_label=label, region_code=region, period=YEAR, unit=unit,
                value=None if all_missing else round(sums[(region, col)] * scale, 2), suppression_status="not_available" if all_missing else "none",
                quality_flag=f"{miss} of {counties[region]} counties not estimated" if miss and not all_missing else None, coverage=COVERAGE))
    return out


def fetch() -> Snapshot:
    snap = Snapshot(dataset="usgs-water-use-2015", adapter="usgs", version_label=date.today().isoformat(), retrieved_at=date.today(), source_urls=[ITEM, URL])
    with http_client(180) as client:
        path = download(client, URL, get_settings().raw_dir / "usgs" / "usco2015v2.0.csv")
    snap.raw_checksums[path.name] = sha256_file(path)
    snap.records = aggregate_usgs(path.read_text(encoding="latin-1"))
    snap.notes.append("County estimates (Dieter and others, 2018, doi:10.5066/F7TB15V5) summed to state and national totals; no county rows stored. "
                      "Populations converted from thousands to persons. Sums of rounded county values can differ slightly from the totals in USGS Circular 1441.")
    return snap
