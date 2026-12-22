"""Water-sector ingestion adapters (pure functions, no network).

Every fixture below is SYNTHETIC: invented systems, counties and dollar amounts in the layout of the real
source files. The tests check that the adapters aggregate and round-trip those values faithfully; none of
the numbers is a statistic.
"""
import json

import pytest

from atlas_ingestion.cwns import parse_cwns
from atlas_ingestion.dwinsa import CATEGORY, SIZE, parse_sheet
from atlas_ingestion.sdwis import BREAKDOWNS, KEEP, aggregate_sdwis, entity_labels, size_category
from atlas_ingestion.tri import aggregate_tri
from atlas_ingestion.usgs import aggregate_usgs
from sector_core import disclosure

SECRETS = ("ZZ", "Synthetic", "Example Street", "operator@", "555-01", "29.76", "-95.36")


def system(primacy, kind="CWS", pop="1000", source="GW", owner="L", n=0, **extra):
    """One SDWIS-shaped row. It deliberately carries identifying columns the aggregator must never read or emit."""
    return {"primacy_agency_code": primacy, "pws_type_code": kind, "primary_source_code": source, "owner_type_code": owner, "population_served_count": pop,
            "pwsid": f"ZZ{n:07d}", "pws_name": f"Synthetic Water System {n}", "address_line1": f"{n} Example Street", "city_name": "Synthetic City",
            "zip_code": "00000", "email_addr": f"operator@synthetic{n}.example", "phone_number": "555-0100", "admin_name": "Synthetic Person",
            "latitude": "29.76", "longitude": "-95.36", "state_code": "OK", **extra}


def cell(records, metric, key, region):
    hits = [r for r in records if (r.metric, r.entity_key, r.region_code) == (metric, key, region)]
    assert len(hits) == 1, (metric, key, region, len(hits))
    return hits[0]


SDWIS_ROWS = (
    # Texas: five community systems (three ground water / local, two surface water / private) and two transient systems
    [system("TX", pop="400", n=i) for i in range(3)]
    + [system("TX", pop="20000", source="SW", owner="P", n=10 + i) for i in range(2)]
    + [system("TX", kind="TNCWS", pop="50", n=20 + i) for i in range(2)]
    # Vermont: four community systems
    + [system("VT", pop="900", n=30 + i) for i in range(4)]
    # a system under EPA-regional / tribal primacy ("09" is not a state): national total only
    + [system("09", pop="700", n=40)]
    # rows that must be ignored or tolerated
    + [system("TX", kind="XX", pop="999999", n=50), system("TX", kind="NTNCWS", pop="not-a-number", n=51)]
)


def test_sdwis_aggregates_to_state_and_nation_only():
    recs = aggregate_sdwis(SDWIS_ROWS, "2099", 3)
    assert {r.entity_type for r in recs} == {"system_category"} and {r.period for r in recs} == {"2099"}
    assert {r.metric: r.unit for r in recs} == {"pws-active-systems": "systems", "pws-population-served": "people"}
    assert {r.entity_key for r in recs} == set(entity_labels())
    assert all(r.region_code == "US" or (len(r.region_code) == 2 and r.region_code.isdigit()) for r in recs)       # nation or state FIPS, nothing finer
    assert len(recs) == len({r.key() for r in recs})                                                             # one record per cell
    # counts and populations add up to the fixture
    assert cell(recs, "pws-active-systems", "pws:cws", "48").value == 5
    assert cell(recs, "pws-population-served", "pws:cws", "48").value == 3 * 400 + 2 * 20000
    assert cell(recs, "pws-active-systems", "pws:cws:groundwater", "50").value == 4
    assert cell(recs, "pws-active-systems", "pws:cws:owner-local-government", "50").value == 4
    assert cell(recs, "pws-active-systems", "pws:cws:size-small", "50").value == 4
    # Texas: the 3-system cells are withheld because the 2-system cell beside them would otherwise fall out by subtraction
    assert cell(recs, "pws-active-systems", "pws:cws:groundwater", "48").value is None
    assert cell(recs, "pws-active-systems", "pws:all", "48").value == 8            # 5 CWS + 2 TNCWS + 1 NTNCWS; the unknown type "XX" is not counted
    assert cell(recs, "pws-active-systems", "pws:cws", "50").value == 4
    # the national cell also holds the system that belongs to no state
    assert cell(recs, "pws-active-systems", "pws:cws", "US").value == 5 + 4 + 1
    assert cell(recs, "pws-population-served", "pws:cws", "US").value == 41200 + 4 * 900 + 700
    # a state with no rows gets a true zero count, not a suppression and not a gap
    empty = cell(recs, "pws-active-systems", "pws:cws", "01")
    assert empty.value == 0 and empty.suppression_status == "none"


def test_sdwis_state_is_the_primacy_agency_not_the_mailing_state():
    recs = aggregate_sdwis(SDWIS_ROWS, "2099", 3)                                  # every fixture row says state_code "OK"
    assert cell(recs, "pws-active-systems", "pws:all", "40").value == 0            # Oklahoma (FIPS 40) receives nothing
    moved = aggregate_sdwis([system("OK", n=i, state_code="TX") for i in range(3)], "2099", 3)
    assert cell(moved, "pws-active-systems", "pws:cws", "40").value == 3 and cell(moved, "pws-active-systems", "pws:cws", "48").value == 0
    assert "State = primacy agency" in cell(moved, "pws-active-systems", "pws:cws", "40").coverage


def test_sdwis_never_emits_a_system_identifier_name_address_contact_or_coordinate():
    recs = aggregate_sdwis(SDWIS_ROWS, "2099", 3)
    dumped = [r.model_dump() for r in recs]
    assert disclosure.find_forbidden(dumped) == []
    text = json.dumps(dumped)
    for secret in SECRETS:
        assert secret not in text, secret
    # the adapter's column whitelist is coded attributes only
    assert not set(KEEP) & disclosure.FORBIDDEN_PUBLIC_FIELDS
    assert set(KEEP) == {"primacy_agency_code", "pws_type_code", "primary_source_code", "owner_type_code", "population_served_count"}


def test_sdwis_suppresses_state_cells_below_the_minimum_cell_size():
    recs = aggregate_sdwis(SDWIS_ROWS, "2099", 3)
    for key in ("pws:tncws", "pws:cws:surface-water", "pws:cws:owner-private", "pws:cws:size-large", "pws:ntncws"):     # two, two, two, two and one system in Texas
        for metric in ("pws-active-systems", "pws-population-served"):
            r = cell(recs, metric, key, "48")
            assert r.value is None and r.suppression_status == "suppressed_by_platform", (metric, key)
            assert "fewer than 3" in r.note
    # no suppressed record keeps a number, and nothing that has a number was built from one or two systems
    assert all(r.value is None for r in recs if r.suppression_status != "none")
    assert all(r.suppression_status == "suppressed_by_platform" for r in recs if r.value is None)
    state_counts = [r.value for r in recs if r.metric == "pws-active-systems" and r.region_code != "US" and r.value is not None]
    assert state_counts and all(v == 0 or v >= 3 for v in state_counts)
    # the threshold is the caller's: at 5 the four Vermont systems are withheld too, at 1 nothing is
    assert cell(aggregate_sdwis(SDWIS_ROWS, "2099", 5), "pws-active-systems", "pws:cws", "50").value is None
    assert all(r.suppression_status == "none" for r in aggregate_sdwis(SDWIS_ROWS, "2099", 1))


def test_sdwis_size_categories_follow_the_published_population_bands():
    assert [size_category(p)[0] for p in (0, 500, 501, 3300, 3301, 10000, 10001, 100000, 100001)] == [
        "size-very-small", "size-very-small", "size-small", "size-small", "size-medium", "size-medium", "size-large", "size-large", "size-very-large"]


# ----------------------------------------------------------------------------- DWINSA
def test_dwinsa_sheet_round_trips_state_and_national_cells():
    rows = [("Synthetic workbook title", None, None, None),
            (None, None, None, None),
            ("Primacy Agency", "Distribution/Transmission", "Treatment", "Unmapped column", "Total"),
            ("Texas", 111.4, 222.6, 5, 334),
            ("Vermont", 10, None, 5, 10),
            ("Puerto Rico", 7, 7, 5, 14),               # territories are in the national total only
            ("Not A State", 1, 1, 1, 2),
            ("Total", 128.4, 229.6, 15, 358)]
    recs = parse_sheet(rows, CATEGORY)
    assert {r.region_code for r in recs} == {"48", "50", "US"}
    assert all((r.metric, r.entity_type, r.unit, r.period, r.period_type) == ("dw-infrastructure-need", "need_category", "USD", "2021/2040", "interval") for r in recs)
    got = {(r.region_code, r.entity_key): r.value for r in recs}
    assert got == {("48", "need:distribution-transmission"): 111, ("48", "need:treatment"): 223, ("48", "need:total"): 334,
                   ("50", "need:distribution-transmission"): 10, ("50", "need:total"): 10,          # the empty Vermont treatment cell is absent, not zero
                   ("US", "need:distribution-transmission"): 128, ("US", "need:treatment"): 230, ("US", "need:total"): 358}
    assert all("January 2021 dollars" in r.coverage for r in recs)
    assert "territories" in next(r.note for r in recs if r.region_code == "US")


def test_dwinsa_system_size_sheet_uses_its_own_entity_keys():
    rows = [("State/Territory", "Large", "Medium", "Small", "NCWS"), ("Texas", 4, 3, 2, 1)]
    recs = parse_sheet(rows, SIZE)
    assert {r.entity_key: r.value for r in recs} == {"need:systems-large": 4, "need:systems-medium": 3, "need:systems-small": 2, "need:systems-non-community": 1}
    with pytest.raises(StopIteration):                       # a sheet without the expected header row is an error, not an empty result
        parse_sheet([("Texas", 1, 2)], SIZE)


# ----------------------------------------------------------------------------- USGS
USGS = """Synthetic preamble line that the real file also has
STATE,STATEFIPS,COUNTY,COUNTYFIPS,FIPS,YEAR,TP-TotPop,PS-Wtotl,PS-TOPop,TO-Wtotl,IR-WFrTo
TX,48,Synthetic County A,001,48001,2015,10.5,1.25,8,100,--
TX,48,Synthetic County B,003,48003,2015,20,2.5,--,200,--
VT,50,Synthetic County C,001,50001,2015,3,0.5,2,30,4
TX,48,Synthetic County A,001,48001,2010,999,999,999,999,999
"""


def test_usgs_sums_counties_to_state_and_nation_and_stores_no_county():
    recs = aggregate_usgs(USGS)
    assert {r.region_code for r in recs} == {"US", "48", "50"} and {r.period for r in recs} == {"2015"}      # the 2010 row is another edition and is ignored
    assert {r.entity_type for r in recs} == {"water_use_category"}
    text = json.dumps([r.model_dump() for r in recs])
    assert "Synthetic County" not in text and "48001" not in text and "50001" not in text
    assert cell(recs, "water-withdrawals", "use:public-supply", "48").value == 3.75
    assert cell(recs, "water-withdrawals", "use:total", "48").value == 300
    assert cell(recs, "water-withdrawals", "use:total", "US").value == 330
    pop = cell(recs, "population-total", "use:total", "48")
    assert pop.value == 30500 and pop.unit == "people"                                                       # thousands -> persons


def test_usgs_missing_estimates_are_flagged_or_not_available_never_zero():
    recs = aggregate_usgs(USGS)
    served = cell(recs, "population-served-public-supply", "use:public-supply", "48")                         # one of two counties not estimated
    assert served.value == 8000 and served.quality_flag == "1 of 2 counties not estimated"
    irrigation = cell(recs, "water-withdrawals", "use:irrigation", "48")                                      # no county estimated
    assert irrigation.value is None and irrigation.suppression_status == "not_available"
    assert cell(recs, "water-withdrawals", "use:irrigation", "50").value == 4
    absent = cell(recs, "water-withdrawals", "use:mining", "US")                                              # the column is not in the file at all
    assert absent.value is None and absent.suppression_status == "not_available"
    assert all(r.suppression_status == "not_available" for r in recs if r.value is None)
    assert not [r for r in recs if r.value == 0]


# ----------------------------------------------------------------------------- CWNS
CWNS = """Synthetic report text. Total reported needs for clean water infrastructure are $9.5 billion as of the survey date.
Table 2. Synthetic table
State   Total needs (millions)   Per capita
Texas  $1,234  $56
Vermont  $7  $1,008
District of Columbia $30 $4
Guam  $99  $9
Not A State  $5  $5
Texas  $1,234,000,000  $56
Some prose that mentions Texas and $5 but is not a table row.
"""


def test_cwns_table_round_trips_state_rows_and_the_stated_national_total():
    recs = parse_cwns(CWNS)
    assert all((r.entity_type, r.entity_key, r.period, r.period_type) == ("need_category", "need:clean-water-total", "2022/2041", "interval") for r in recs)
    total = {r.region_code: r.value for r in recs if r.metric == "cw-infrastructure-need"}
    per_capita = {r.region_code: r.value for r in recs if r.metric == "cw-infrastructure-need-per-capita"}
    # territories and unknown names are skipped; the repeated Texas row (the appendix, in another unit) does not overwrite the first
    assert total == {"48": 1234, "50": 7, "11": 30, "US": 9.5e9}
    assert per_capita == {"48": 56, "50": 1008, "11": 4}                    # the source's own per-capita figures; no national one is computed
    national = next(r for r in recs if r.region_code == "US")
    assert "$9.5 billion" in national.note and national.quality_flag == "rounded by source"
    assert {r.unit for r in recs} == {"USD", "USD per person"}


def test_cwns_without_a_stated_national_figure_emits_no_national_record():
    recs = parse_cwns("Texas  $1,234  $56\nVermont  $7  $8\n")
    assert {r.region_code for r in recs} == {"48", "50"}                    # the national total is never summed up from the states
    assert parse_cwns("no table here") == []


# ----------------------------------------------------------------------------- TRI (water view)
def tri_row(state, n, water="", potw="", unit="Pounds"):
    return {"ST": state, "TRIFD": f"ZZ{n:013d}", "FACILITY NAME": f"Synthetic Facility {n}", "STREET ADDRESS": f"{n} Example Street",
            "LATITUDE": "29.76", "LONGITUDE": "-95.36", "UNIT OF MEASURE": unit, "5.3 - WATER": water, "POTW - TOTAL TRANSFERS": potw}


def test_tri_water_view_aggregates_by_state_suppresses_small_cells_and_keeps_no_facility_attribute():
    rows = ([tri_row("TX", i, water="100", potw="10") for i in range(3)] + [tri_row("TX", 0, water="50")]        # a second form from facility 0
            + [tri_row("VT", 10 + i, potw="5") for i in range(2)]                                                 # two facilities: below the minimum cell
            + [tri_row("TX", 20, water="7", unit="Grams"), tri_row("TX", 21)])                                    # dioxin form in grams; form with no water pathway
    recs = aggregate_tri(rows, 2099, 3)
    assert {r.metric for r in recs} == {"tri-water-reporting-facilities", "tri-water-releases", "tri-potw-transfers"}
    assert {r.entity_key for r in recs} == {"tri:all-industries"} and all(r.region_code == "US" or len(r.region_code) == 2 for r in recs)
    assert cell(recs, "tri-water-reporting-facilities", "tri:all-industries", "48").value == 3                     # distinct facilities, not forms
    assert cell(recs, "tri-water-releases", "tri:all-industries", "48").value == 350
    assert cell(recs, "tri-potw-transfers", "tri:all-industries", "48").value == 30
    assert cell(recs, "tri-potw-transfers", "tri:all-industries", "US").value == 40
    for metric in ("tri-water-reporting-facilities", "tri-water-releases", "tri-potw-transfers"):
        vt = cell(recs, metric, "tri:all-industries", "50")
        assert vt.value is None and vt.suppression_status == "suppressed_by_platform"
    assert all(r.value is None for r in recs if r.suppression_status != "none")
    text = json.dumps([r.model_dump() for r in recs])
    assert disclosure.find_forbidden([r.model_dump() for r in recs]) == []
    for secret in SECRETS:
        assert secret not in text, secret


def test_sdwis_suppressed_cells_cannot_be_recovered_by_subtraction():
    # synthetic: 2 very small, 5 small and 9 medium community systems in one state
    rows = [system("OK", n=i, pop=p) for i, p in enumerate(["100"] * 2 + ["1000"] * 5 + ["5000"] * 9)]
    recs = aggregate_sdwis(rows, "2099", 3)
    sizes = {k: cell(recs, "pws-active-systems", f"pws:cws:{k}", "40") for k in ("size-very-small", "size-small", "size-medium")}
    assert cell(recs, "pws-active-systems", "pws:cws", "40").value == 16
    assert sizes["size-very-small"].value is None
    assert sizes["size-small"].value is None and "subtraction" in sizes["size-small"].note
    assert sizes["size-medium"].value == 9
    for children in BREAKDOWNS:
        for region in {r.region_code for r in recs} - {"US"}:
            for metric in ("pws-active-systems", "pws-population-served"):
                withheld = [k for k in children if cell(recs, metric, k, region).value is None]
                assert len(withheld) != 1, (region, metric, children)
