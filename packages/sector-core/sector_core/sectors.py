"""The 16 U.S. critical infrastructure sectors and the per-sector configuration object.

Adding a sector to the platform means: add a SectorConfig, provide that sector's seed files and (optionally)
sector-specific adapters. Models, API routers and UI shells are shared. This repository implements sector 16.
"""
from __future__ import annotations

from dataclasses import dataclass

# (slug, name, Sector Risk Management Agency) as listed by CISA.
SECTORS: list[tuple[str, str, str]] = [
    ("chemical", "Chemical", "Cybersecurity and Infrastructure Security Agency (DHS)"),
    ("commercial-facilities", "Commercial Facilities", "Cybersecurity and Infrastructure Security Agency (DHS)"),
    ("communications", "Communications", "Cybersecurity and Infrastructure Security Agency (DHS)"),
    ("critical-manufacturing", "Critical Manufacturing", "Cybersecurity and Infrastructure Security Agency (DHS)"),
    ("dams", "Dams", "Cybersecurity and Infrastructure Security Agency (DHS)"),
    ("defense-industrial-base", "Defense Industrial Base", "Department of Defense"),
    ("emergency-services", "Emergency Services", "Cybersecurity and Infrastructure Security Agency (DHS)"),
    ("energy", "Energy", "Department of Energy"),
    ("financial-services", "Financial Services", "Department of the Treasury"),
    ("food-and-agriculture", "Food and Agriculture", "Department of Agriculture and Department of Health and Human Services"),
    ("government-services-and-facilities", "Government Services and Facilities", "General Services Administration and Federal Protective Service (DHS)"),
    ("healthcare-and-public-health", "Healthcare and Public Health", "Department of Health and Human Services"),
    ("information-technology", "Information Technology", "Cybersecurity and Infrastructure Security Agency (DHS)"),
    ("nuclear", "Nuclear Reactors, Materials, and Waste", "Cybersecurity and Infrastructure Security Agency (DHS)"),
    ("transportation-systems", "Transportation Systems", "Department of Homeland Security and Department of Transportation"),
    ("water-and-wastewater", "Water and Wastewater Systems", "Environmental Protection Agency"),
]


@dataclass(frozen=True)
class SectorConfig:
    slug: str
    name: str
    number: int
    classification_roots: tuple[str, ...]   # roots in the statistical classification (NAICS)
    description: str
    product_name: str = ""                  # display name of the Atlas for this sector
    primary_entity: str = ""                # observation entity key used as the default statistical footprint
    business_dataset: str = ""              # dataset holding state-level business counts for the primary entity
    headline_entities: tuple[str, ...] = () # entities summarised on state profile pages


CHEMICAL = SectorConfig(
    slug="chemical",
    name="Chemical",
    number=1,
    classification_roots=("325",),
    description=(
        "The Chemical Sector manufactures, stores, uses and transports chemicals that other industries and "
        "everyday life depend on. NAICS 325 (Chemical Manufacturing) is its main statistical footprint."
    ),
    product_name="Chemical Intelligence Atlas",
    primary_entity="naics:325",
    business_dataset="census-cbp-naics325",
    headline_entities=("naics:325",),
)

WATER = SectorConfig(
    slug="water-and-wastewater",
    name="Water and Wastewater Systems",
    number=16,
    classification_roots=("2213",),
    description=(
        "The Water and Wastewater Systems Sector provides drinking water and treats wastewater for almost every "
        "home, hospital, business and fire hydrant in the United States. It is made up of public water systems "
        "regulated under the Safe Drinking Water Act and wastewater collection and treatment systems regulated "
        "under the Clean Water Act. Most are owned by local governments, so the sector is only partly visible in "
        "business statistics: NAICS 2213 (Water, Sewage and Other Systems) measures its private-sector part. "
        "The Environmental Protection Agency is the Sector Risk Management Agency."
    ),
    product_name="Water and Wastewater Systems Intelligence Atlas",
    primary_entity="naics:2213",
    business_dataset="census-cbp-water",
    headline_entities=("naics:2213", "pws:all", "pws:cws", "need:total", "need:clean-water-total", "use:total", "use:public-supply",
                       "tri:all-industries"),
)

SECTOR_CONFIGS: dict[str, SectorConfig] = {CHEMICAL.slug: CHEMICAL, WATER.slug: WATER}


def current_sector() -> SectorConfig:
    from .settings import get_settings

    return SECTOR_CONFIGS[get_settings().sector]
