"""EPA 7th Drinking Water Infrastructure Needs Survey and Assessment: 20-year need by state.

Source: the "7th DWINSA Total Need" workbook published by EPA (state totals by type of need and by system size).
"""
from __future__ import annotations

import io
from datetime import date

from sector_core.settings import get_settings

from .core import ObservationRecord, Snapshot, download, http_client, sha256_file
from .regions import STATE_FIPS

URL = "https://www.epa.gov/system/files/other-files/2023-09/7th%20DWINSA%20Total%20Need.xlsx"
PERIOD = "2021/2040"
NAME_TO_FIPS = {v[1]: k for k, v in STATE_FIPS.items()}
CATEGORY = {"Distribution/Transmission": ("need:distribution-transmission", "Distribution and transmission"),
            "Treatment": ("need:treatment", "Treatment"), "Storage": ("need:storage", "Storage"), "Source": ("need:source", "Source"),
            "Other": ("need:other", "Other"), "Total": ("need:total", "Total 20-year need")}
SIZE = {"Large": ("need:systems-large", "Large community water systems (serving more than 100,000 people)"),
        "Medium": ("need:systems-medium", "Medium community water systems (serving 3,301 to 100,000 people)"),
        "Small": ("need:systems-small", "Small community water systems (serving 3,300 or fewer people)"),
        "NCWS": ("need:systems-non-community", "Not-for-profit non-community water systems"),
        "ANV": ("need:systems-alaska-native-village", "Alaska Native Village water systems"),
        "AI": ("need:systems-american-indian", "American Indian water systems")}
COVERAGE = ("EPA 7th Drinking Water Infrastructure Needs Survey and Assessment (2021 survey); 20-year need, January 2021 through December 2040, "
            "in January 2021 dollars; infrastructure eligible for Drinking Water State Revolving Fund assistance")


def parse_sheet(rows: list[tuple], mapping: dict[str, tuple[str, str]]) -> list[ObservationRecord]:
    """Parse one 'Needs by ...' sheet (header row beginning 'Primacy Agency'). Pure function."""
    header_i = next(i for i, r in enumerate(rows) if r and str(r[0] or "").strip() in ("Primacy Agency", "State/Territory"))
    header = [str(c).strip() if c is not None else "" for c in rows[header_i]]
    out: list[ObservationRecord] = []
    for r in rows[header_i + 1:]:
        name = str(r[0] or "").strip()
        region = "US" if name == "Total" else NAME_TO_FIPS.get(name)
        if region is None:
            continue  # territories and tribal rows are part of the U.S. total only
        for col, cell in zip(header[1:], r[1:]):
            if col not in mapping or cell is None:
                continue
            key, label = mapping[col]
            out.append(ObservationRecord(
                metric="dw-infrastructure-need", entity_type="need_category", entity_key=key, entity_label=label, region_code=region,
                period=PERIOD, period_type="interval", value=round(float(cell)), unit="USD", coverage=COVERAGE,
                note="The U.S. total includes territories, American Indian and Alaska Native Village systems." if region == "US" else None))
    return out


def fetch() -> Snapshot:
    import openpyxl

    snap = Snapshot(dataset="epa-dwinsa-7", adapter="dwinsa", version_label=date.today().isoformat(), retrieved_at=date.today(), source_urls=[URL])
    with http_client(120) as client:
        path = download(client, URL, get_settings().raw_dir / "dwinsa" / "dwinsa7_total_need.xlsx")
    snap.raw_checksums[path.name] = sha256_file(path)
    wb = openpyxl.load_workbook(io.BytesIO(path.read_bytes()), data_only=True, read_only=True)
    snap.records = (parse_sheet(list(wb["Needs by Category"].iter_rows(values_only=True)), CATEGORY)
                    + parse_sheet(list(wb["Needs by System Type"].iter_rows(values_only=True)), SIZE))
    snap.notes.append("The workbook's header says 'millions of January 2021 dollars' but the cells hold dollars: the U.S. total cell is "
                      "629,063,452,355, matching the $625 billion (states and territories) plus tribal need stated on EPA's page. Stored as dollars, rounded to the dollar.")
    snap.notes.append("EPA later published a lead-service-line update to the allotment data; this dataset is the September 2023 workbook and excludes that update.")
    return snap
