"""EPA 2022 Clean Watersheds Needs Survey: total and per-capita reported need by state.

EPA's data dashboard was not reachable by an automated client when this adapter was written, so the
figures are read from Table 2 of the published Report to Congress (PDF).
"""
from __future__ import annotations

import re
from datetime import date

from sector_core.settings import get_settings

from .core import ObservationRecord, Snapshot, download, http_client, sha256_file
from .regions import STATE_FIPS

URL = "https://www.epa.gov/system/files/documents/2024-05/2022-cwns-report-to-congress.pdf"
PERIOD = "2022/2041"
NAME_TO_FIPS = {v[1]: k for k, v in STATE_FIPS.items()}
ROW = re.compile(r"^\s*([A-Z][A-Za-z.\- ]+?)\s+\$([\d,]+)\s+\$([\d,]+)\s*$")
NATIONAL = re.compile(r"total\s+reported\s+needs\s+for\s+clean\s+water\s+infrastructure\s+are\s+\$([\d.]+)\s+billion", re.I)
COVERAGE = ("EPA 2022 Clean Watersheds Needs Survey Report to Congress; reported 20-year capital need as of 1 January 2022 for projects "
            "eligible for Clean Water State Revolving Fund assistance (wastewater, stormwater, decentralized treatment and nonpoint source control); January 2022 dollars")


def parse_cwns(text: str) -> list[ObservationRecord]:
    """Parse the text of the Report to Congress (pure function)."""
    out: list[ObservationRecord] = []
    seen: set[str] = set()
    for line in text.splitlines():
        mt = ROW.match(line)
        if not mt:
            continue
        fips = NAME_TO_FIPS.get(mt.group(1).strip())
        if fips is None or fips in seen:
            continue  # territories are part of the national total only; Appendix C repeats state rows in another unit
        seen.add(fips)
        common = dict(entity_type="need_category", entity_key="need:clean-water-total", entity_label="Total reported clean water need",
                      region_code=fips, period=PERIOD, period_type="interval", coverage=COVERAGE)
        out.append(ObservationRecord(metric="cw-infrastructure-need", unit="USD", value=float(mt.group(2).replace(",", "")),
                                     quality_flag="rounded to the nearest million by source", **common))
        out.append(ObservationRecord(metric="cw-infrastructure-need-per-capita", unit="USD per person", value=float(mt.group(3).replace(",", "")), **common))
    nat = NATIONAL.search(text)
    if nat:
        out.append(ObservationRecord(metric="cw-infrastructure-need", unit="USD", value=round(float(nat.group(1)) * 1e9), quality_flag="rounded by source",
                                     entity_type="need_category", entity_key="need:clean-water-total", entity_label="Total reported clean water need",
                                     region_code="US", period=PERIOD, period_type="interval", coverage=COVERAGE,
                                     note=f"Source states '${nat.group(1)} billion'; includes U.S. territories; excludes tribal wastewater needs, which the Indian Health Service surveys separately."))
    return out


def fetch() -> Snapshot:
    import pypdf

    snap = Snapshot(dataset="epa-cwns-2022", adapter="cwns", version_label=date.today().isoformat(), retrieved_at=date.today(), source_urls=[URL])
    with http_client(180) as client:
        path = download(client, URL, get_settings().raw_dir / "cwns" / "2022-cwns-report-to-congress.pdf")
    snap.raw_checksums[path.name] = sha256_file(path)
    text = "\n".join(page.extract_text() or "" for page in pypdf.PdfReader(str(path)).pages)
    snap.records = parse_cwns(text)
    states = len({r.region_code for r in snap.records if r.region_code != "US"})
    snap.notes.append(f"Table 2 of the Report to Congress parsed from the PDF text: {states} of 51 (50 states and the District of Columbia) matched. "
                      "Per-capita values are EPA's own; the Atlas does not recompute them.")
    return snap
