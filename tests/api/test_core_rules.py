"""Publication workflow, roles, disclosure rules and ingestion validation (no HTTP)."""
from types import SimpleNamespace

import pytest

from sector_core import disclosure
from sector_core import publication as pub


def rec(status="draft", classification=pub.PUBLIC_STATISTICAL):
    return SimpleNamespace(status=status, classification=classification)


def test_workflow_cannot_skip_steps():
    r = rec()
    with pytest.raises(pub.WorkflowError):
        pub.transition(r, "published", "administrator")
    for step in ("validated", "reviewed", "approved", "published"):
        pub.transition(r, step, "administrator")
    assert r.status == "published"


def test_only_administrator_publishes_and_reviewer_reviews():
    r = rec("approved")
    with pytest.raises(pub.WorkflowError):
        pub.transition(r, "published", "reviewer")
    r2 = rec("validated")
    with pytest.raises(pub.WorkflowError):
        pub.transition(r2, "reviewed", "research_contributor")
    pub.transition(r2, "reviewed", "reviewer")


@pytest.mark.parametrize("cls", [pub.PRIVATE_ORGANIZATIONAL, pub.RESTRICTED, pub.REJECTED])
def test_non_public_classifications_can_never_be_published(cls):
    with pytest.raises(pub.WorkflowError):
        pub.transition(rec("approved", cls), "published", "administrator")
    assert not disclosure.is_public(rec("published", cls))


def test_roles_are_capabilities_not_a_simple_ladder():
    assert pub.has_role("administrator", "reviewer")
    assert pub.has_role("organization_assessment_user", "registered_learner")
    assert not pub.has_role("research_contributor", "organization_assessment_user")
    assert not pub.has_role("registered_learner", "organization_assessment_user")
    assert not pub.has_role(None, "registered_learner")
    assert not pub.has_role("made-up", "public")


def test_minimum_cell_size_and_geography():
    assert not disclosure.cell_is_disclosable(None)
    assert not disclosure.cell_is_disclosable(2)
    assert disclosure.cell_is_disclosable(3)
    assert "county" not in disclosure.ALLOWED_GEO_LEVELS and "facility" not in disclosure.ALLOWED_GEO_LEVELS
    assert set(disclosure.ALLOWED_GEO_LEVELS) == {"nation", "region", "state"}          # state is the finest geography
    # a CLASS of water system may carry statistics; a single system, facility, utility or permit may not
    assert {"system_category", "need_category", "water_use_category"} <= set(disclosure.ALLOWED_OBSERVATION_ENTITIES)
    assert not {"facility", "water_system", "public_water_system", "pws", "utility", "organization", "permit", "site", "county", "place"} & set(disclosure.ALLOWED_OBSERVATION_ENTITIES)


def test_scrub_removes_forbidden_fields_recursively():
    field = sorted(disclosure.FORBIDDEN_PUBLIC_FIELDS)[0]
    payload = {"ok": 1, field: "x", "nested": [{field: "y", "keep": 2}]}
    assert disclosure.find_forbidden(payload)
    clean = disclosure.scrub(payload)
    assert clean == {"ok": 1, "nested": [{"keep": 2}]}
    assert not disclosure.find_forbidden(clean)


WATER_IDENTIFIERS = ("pwsid", "pws_name", "npdes_id", "email_addr", "phone_number", "admin_name", "address", "street_address", "facility_name",
                     "facility_id", "trifd", "frs_id", "latitude", "longitude", "coordinates")


@pytest.mark.parametrize("field", WATER_IDENTIFIERS)
def test_system_level_identifiers_are_forbidden_in_public_payloads(field):
    assert field in disclosure.FORBIDDEN_PUBLIC_FIELDS
    payload = {"rows": [{"state": "48", "value": 1, field: "x"}], "meta": {field.upper(): "y", "ok": True}}      # matching is case-insensitive
    assert sorted(disclosure.find_forbidden(payload)) == sorted([f"rows[0].{field}", f"meta.{field.upper()}"])
    clean = disclosure.scrub(payload)
    assert clean == {"rows": [{"state": "48", "value": 1}], "meta": {"ok": True}}
    assert disclosure.find_forbidden(clean) == []


def test_observation_record_cannot_carry_system_identifiers():
    """The record schema has no slot for an identifier, name, address or coordinate: extra keys are dropped, never stored."""
    from atlas_ingestion.core import ObservationRecord
    r = ObservationRecord(metric="pws-active-systems", entity_type="system_category", entity_key="pws:cws", region_code="48", period="2099", value=5, unit="systems",
                          pwsid="ZZ0000001", pws_name="Synthetic Test Water System", address="1 Example Street", latitude=1.0, longitude=2.0)
    dumped = r.model_dump()
    assert not set(dumped) & disclosure.FORBIDDEN_PUBLIC_FIELDS
    assert "ZZ0000001" not in str(dumped) and "Synthetic Test Water System" not in str(dumped) and "Example Street" not in str(dumped)


def test_observation_record_rejects_non_finite_values():
    from atlas_ingestion.core import ObservationRecord
    with pytest.raises(ValueError):
        ObservationRecord(metric="establishments", entity_type="industry", entity_key="naics:2213", period="2023", value=float("nan"), unit="establishments")
    with pytest.raises(ValueError):
        ObservationRecord(metric="pws-active-systems", entity_type="system_category", entity_key="pws:cws", period="2026", value=float("inf"), unit="systems")
    assert ObservationRecord(metric="establishments", entity_type="industry", entity_key="naics:2213", period="2023", value=None, unit="establishments").value is None


def test_validation_rejects_unknown_metric_and_fine_geography(seeded):
    from atlas_ingestion.core import ObservationRecord, validate_records
    from sector_core.db import session_scope
    good = ObservationRecord(metric="establishments", entity_type="industry", entity_key="naics:2213", period="2023", value=10, unit="establishments")
    unknown = good.model_copy(update={"metric": "not-a-metric"})
    county = good.model_copy(update={"region_code": "48201"})          # a county FIPS: finer than the platform publishes
    facility = good.model_copy(update={"entity_type": "facility", "entity_key": "site-1"})
    with session_scope() as s:
        valid, report = validate_records(s, [good, good, unknown, county, facility])
    assert len(valid) == 1, report
    assert report["rows_rejected"] == 4


def _pws(**update):
    from atlas_ingestion.core import ObservationRecord
    base = dict(metric="pws-active-systems", entity_type="system_category", entity_key="pws:cws", region_code="48", period="2099", value=7, unit="systems")
    return ObservationRecord(**(base | update))


@pytest.mark.parametrize("update,reason", [
    ({"region_code": "48201"}, "region_not_permitted"),                                                  # county FIPS
    ({"region_code": "4835000"}, "region_not_permitted"),                                                # place FIPS
    ({"region_code": "77002"}, "region_not_permitted"),                                                  # ZIP code
    ({"region_code": "ZZ0000001"}, "region_not_permitted"),                                              # a system identifier used as geography
    ({"entity_type": "public_water_system", "entity_key": "ZZ0000001"}, "entity_type_not_permitted"),    # one water system
    ({"entity_type": "facility", "entity_key": "synthetic-treatment-plant"}, "entity_type_not_permitted"),
    ({"entity_type": "utility", "entity_key": "synthetic-utility"}, "entity_type_not_permitted"),
    ({"entity_type": "permit", "entity_key": "ZZ0000001"}, "entity_type_not_permitted"),                 # one discharge permit
    ({"entity_type": "county", "entity_key": "48201"}, "entity_type_not_permitted"),
])
def test_validation_rejects_system_level_and_sub_state_water_records(seeded, update, reason):
    from atlas_ingestion.core import validate_records
    from sector_core.db import session_scope
    with session_scope() as s:
        valid, report = validate_records(s, [_pws(), _pws(**update)])
    assert [r.region_code for r in valid] == ["48"] and valid[0].entity_type == "system_category", report
    assert report["rows_rejected"] == 1 and report["rejections"] == {reason: 1}


def test_validation_never_lets_a_missing_value_pass_as_a_number_or_a_suppressed_cell_keep_its_value(seeded):
    from atlas_ingestion.core import validate_records
    from sector_core.db import session_scope
    silent_gap = _pws(value=None)                                                        # missing with no stated reason
    leaked = _pws(region_code="06", suppression_status="suppressed_by_platform")          # "suppressed" but the number is still there
    wrong_unit = _pws(region_code="36", unit="people")
    negative = _pws(region_code="12", value=-1)
    suppressed = _pws(region_code="01", value=None, suppression_status="suppressed_by_platform")
    with session_scope() as s:
        valid, report = validate_records(s, [silent_gap, leaked, wrong_unit, negative, suppressed])
    assert valid == [suppressed], report
    assert report["rejections"] == {"missing_value_without_reason": 1, "suppressed_but_has_value": 1, "unit_mismatch": 1, "negative_value": 1}
    assert report["missing_values"] == 1


def test_loader_stores_nothing_from_rejected_system_level_or_sub_state_rows(seeded):
    """End to end through the loader: only the state-level category row reaches the database, as an unpublished version."""
    from sqlalchemy import select

    from atlas_ingestion.core import Snapshot, load_snapshot
    from sector_core import models as m
    from sector_core.db import session_scope
    label = "2099-01-01-disclosure-test"
    snap = Snapshot(dataset="epa-sdwis-inventory", adapter="sdwis", version_label=label, retrieved_at="2099-01-01", source_urls=["https://example.test/x"],
                    records=[_pws(), _pws(region_code="48201"), _pws(entity_type="public_water_system", entity_key="ZZ0000001", entity_label="Synthetic Test Water System")])
    with session_scope() as s:
        version = load_snapshot(s, snap, publish=False)
        try:
            assert version.status == "validated" and version.row_count == 1
            assert version.quality_report["rejections"] == {"region_not_permitted": 1, "entity_type_not_permitted": 1}
            stored = s.scalars(select(m.StatisticalObservation).where(m.StatisticalObservation.dataset_version_id == version.id)).all()
            assert [(o.entity_type, o.entity_key, o.region_code, o.status) for o in stored] == [("system_category", "pws:cws", "48", "validated")]
            everything = s.scalars(select(m.StatisticalObservation)).all()
            assert not [o for o in everything if "ZZ0000001" in (o.entity_key or "") or "Synthetic Test" in (o.entity_label or "") or o.region_code == "48201"]
        finally:                                                     # leave no trace for the tests that follow
            for o in s.scalars(select(m.StatisticalObservation).where(m.StatisticalObservation.dataset_version_id == version.id)):
                s.delete(o)
            for item in s.scalars(select(m.ReviewItem).where(m.ReviewItem.item_ref == str(version.id), m.ReviewItem.item_type == "dataset_version")):
                s.delete(item)
            s.delete(version)


def test_seeded_observations_are_state_level_categories_with_no_system_identifiers(seeded):
    import re

    from sqlalchemy import select

    from atlas_ingestion.sdwis import entity_labels
    from sector_core import models as m
    from sector_core.db import session_scope
    identifier = re.compile(r"\b[A-Z]{2}\d{7}\b|\b\d{9}\b")           # PWSID-shaped (two letters or digits + seven digits) or NPDES-shaped keys
    with session_scope() as s:
        levels = {r.code: r.level for r in s.scalars(select(m.GeographicRegion))}
        rows = s.execute(select(m.StatisticalObservation.entity_type, m.StatisticalObservation.entity_key, m.StatisticalObservation.entity_label,
                                m.StatisticalObservation.region_code).distinct()).all()
    assert rows and set(levels.values()) <= set(disclosure.ALLOWED_GEO_LEVELS)
    for entity_type, key, label, region in rows:
        assert entity_type in disclosure.ALLOWED_OBSERVATION_ENTITIES, (entity_type, key)
        assert levels[region] in disclosure.ALLOWED_GEO_LEVELS, region
        assert not identifier.search(key) and not identifier.search(label or ""), (key, label)
    system_keys = {key for entity_type, key, _, _ in rows if entity_type == "system_category"}
    # only named classes of system (all community water systems, all treatment works...), never a per-system key
    assert system_keys and all(re.fullmatch(r"(pws|potw):[a-z][a-z:\-]*", k) for k in system_keys), system_keys
    assert {k for k in system_keys if k.startswith("pws:")} <= set(entity_labels())
