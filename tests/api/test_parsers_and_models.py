"""Ingestion parsers (pure functions), simulations and assessment scoring."""
from atlas_analytics.assessment import score
from atlas_ingestion.bls import SERIES, parse_bls
from atlas_ingestion.cbp import parse_cbp
from atlas_simulation.models import MODELS, parameter_schema, run_model, sensitivity

# Synthetic rows in the layout of the CBP "complete" state file. The numbers are made up for the test.
CBP = """fipstate,naics,lfo,emp_nf,emp,qp1_nf,qp1,ap_nf,ap,est
48,2213//,-,G,7400,G,1,G,900000,127
48,22131/,-,D,0,D,0,D,0,40
48,2213//,C,G,100,G,1,G,1,5
48,221310,-,G,50,G,1,G,1,7
48,325///,-,G,5,G,1,G,1,9
48,23711/,-,H,300,H,1,H,2000,11
"""


def test_cbp_parser_keeps_water_industry_totals_and_marks_withheld_cells_missing():
    rows = parse_cbp(CBP, 2023, national=False)
    assert rows and {r.entity_key for r in rows} == {"naics:2213", "naics:22131", "naics:22132", "naics:22133", "naics:23711"}   # chemical manufacturing (325) is ignored
    assert all(r.entity_type == "industry" and (r.region_code == "US" or len(r.region_code) == 2) for r in rows)
    tx = [r for r in rows if r.region_code == "48"]
    est = [r for r in tx if r.metric == "establishments" and r.entity_key == "naics:2213"]
    assert len(est) == 1 and est[0].value == 127           # the legal-form sub-row (lfo=C) is not double counted
    pay = [r for r in tx if r.metric == "annual-payroll" and r.entity_key == "naics:2213"]
    assert pay[0].value == 900000 * 1000 and pay[0].unit == "USD" and pay[0].quality_flag.startswith("G")     # $1,000 -> dollars, noise flag kept
    emp = [r for r in tx if r.metric == "employment" and r.entity_key == "naics:22131"]
    assert emp and emp[0].value is None and emp[0].suppression_status == "suppressed_by_source"   # withheld is missing, never zero
    # states the source file omits are recorded as withheld-by-source, not silently dropped and not zero
    absent = [r for r in rows if r.region_code == "01"]
    assert absent and all(r.value is None and r.suppression_status == "suppressed_by_source" for r in absent)
    # ...and so is an industry with no row in a state that is otherwise present
    sewage = [r for r in tx if r.entity_key == "naics:22132"]
    assert len(sewage) == 3 and all(r.value is None and r.suppression_status == "suppressed_by_source" for r in sewage)


def test_cbp_national_file_is_recorded_under_the_us_and_government_scope_is_stated():
    rows = parse_cbp(CBP, 2023, national=True)
    assert rows and {r.region_code for r in rows} == {"US"}
    assert all("government-owned utilities are largely out of scope" in r.coverage for r in rows)   # CBP is the private-sector part only


def test_bls_parser_ignores_unknown_series_and_missing_values():
    sid = next(iter(SERIES))
    payload = {"status": "REQUEST_SUCCEEDED", "message": [], "Results": {"series": [
        {"seriesID": sid, "data": [{"year": "2026", "period": "M10", "value": "377.385", "footnotes": [{}]}, {"year": "2026", "period": "M09", "value": "-", "footnotes": [{}]},
                                   {"year": "2026", "period": "M13", "value": "370.0", "footnotes": [{}]}]},
        {"seriesID": "UNKNOWN", "data": [{"year": "2026", "period": "M10", "value": "1", "footnotes": [{}]}]}]}}
    records, _ = parse_bls(payload)
    assert {r.period for r in records if r.value is not None} == {"2026-10"}
    assert all(r.value is None or r.value > 0 for r in records)
    assert all(r.suppression_status == "not_available" for r in records if r.value is None) and any(r.value is None for r in records)   # "-" is missing, never zero


def test_bls_series_are_water_prices_and_private_employment_kept_as_separate_entities():
    assert {v[1] for v in SERIES.values()} == {"cpi:water-and-sewerage", "cpi:water-sewer-trash", "cpi:all-items", "naics:2213"}
    payload = {"status": "REQUEST_SUCCEEDED", "message": [], "Results": {"series": [
        {"seriesID": sid, "data": [{"year": "2099", "period": "M01", "value": "12.5", "footnotes": [{}]}]} for sid in SERIES]}}
    records, _ = parse_bls(payload)
    by_key = {r.entity_key: r for r in records}
    assert set(by_key) == {v[1] for v in SERIES.values()} and all(r.region_code == "US" and r.period == "2099-01" for r in records)
    cpi, ces = by_key["cpi:water-and-sewerage"], by_key["naics:2213"]
    assert (cpi.metric, cpi.entity_type, cpi.unit, cpi.value) == ("consumer-price-index", "series", "index", 12.5)       # an index is stored as published
    assert (ces.metric, ces.entity_type, ces.unit, ces.value) == ("employment", "industry", "employees", 12500)          # thousands -> persons
    assert "private sector" in ces.coverage                                                                              # the scope travels with the number


def test_every_simulation_is_reproducible_and_labelled_synthetic():
    for slug in MODELS:
        a, b, c = run_model(slug, {}, 7), run_model(slug, {}, 7), run_model(slug, {}, 8)
        assert a["series"] == b["series"] and a["summary"] == b["summary"], slug
        assert a["synthetic"] is True and "synthetic" in a["notice"].lower()
        assert a["seed"] == 7 and a["headline"]["label"]
        if slug != "inventory-dynamics":                    # the system-dynamics model is deterministic
            assert a["series"] != c["series"], slug


def test_simulation_parameters_are_bounded_and_levers_are_defensive():
    import pytest
    for slug in MODELS:
        schema = parameter_schema(slug)
        assert schema and all(p["min"] <= p["default"] <= p["max"] for p in schema)
        with pytest.raises(Exception):
            run_model(slug, {schema[0]["name"]: schema[0]["max"] * 1000 + 1e9}, 1)
        s = sensitivity(slug, {}, 3)
        levers = {p["name"] for p in schema if p["lever"]}
        assert {r["parameter"] for r in s["rows"]} <= levers and s["rows"]


def test_more_reserve_inventory_does_not_reduce_service_level():
    low = run_model("supply-disruption", {"reserve_days": 0}, 11)["headline"]["value"]
    high = run_model("supply-disruption", {"reserve_days": 20}, 11)["headline"]["value"]
    assert high >= low


TEMPLATE = {"scale": [{"level": i, "name": n} for i, n in enumerate(["Not assessed", "Initial", "Developing", "Defined", "Managed", "Continuously improving"])],
            "disclaimer": "educational", "domains": [
                {"key": "a", "name": "A", "practices": [{"key": "a1", "text": "A1", "evidence": "doc"}, {"key": "a2", "text": "A2"}]},
                {"key": "b", "name": "B", "practices": [{"key": "b1", "text": "B1"}]}]}


def test_assessment_scoring_treats_unrated_as_missing_not_zero():
    r = score(TEMPLATE, {"a1": {"level": 4, "evidence_checked": True}, "ghost": {"level": 5}})
    a, b = r["domains"]
    assert a["average"] == 4 and a["assessed"] == 1          # a2 is unrated and excluded, not averaged in as 0
    assert b["average"] is None and b["level_name"] == "Not assessed"
    assert r["overall"] == 4 and r["completion"]["assessed"] == 1 and r["completion"]["practices"] == 3
    empty = score(TEMPLATE, {})
    assert empty["overall"] is None and all(not v for v in empty["roadmap"].values())


def test_assessment_roadmap_prioritises_lowest_practices():
    r = score(TEMPLATE, {"a1": {"level": 1}, "a2": {"level": 2}, "b1": {"level": 3}})
    assert [x["practice"] for x in r["roadmap"]["Now"]] == ["A1"]
    assert [x["practice"] for x in r["roadmap"]["Next"]] == ["A2"]
    assert [x["practice"] for x in r["roadmap"]["Later"]] == ["B1"]
