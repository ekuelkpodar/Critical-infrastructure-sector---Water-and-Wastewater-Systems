# Disclosure policy

The Atlas exists for education, public health protection, defensive cybersecurity and resilience in the Water and Wastewater Systems sector. It must never become a tool for reconnaissance or attack planning. Public availability of a source does not make every combination of its data appropriate to republish; this policy describes what the platform publishes, what it refuses to hold, and how that is enforced.

## What the Atlas publishes

- National, regional and state-level statistics from public sources, with source suppression preserved.
- Educational descriptions of water and wastewater systems, substances (contaminants, treatment chemicals and water quality parameters), generic facility *types*, technologies, threat *categories*, defensive controls, water safety practices, regulations and incidents documented in public records.
- Relationships between **categories** (kinds of organisation, sectors, source waters and critical inputs), each labelled with its evidence status.
- Synthetic simulations of fictional systems.

## What the Atlas does not hold or publish

- Locations, coordinates or addresses of real facilities, intakes, wells, plants, tanks or pump stations; any map layer below state level.
- Records of individual public water systems or utilities: no PWSID, system name, address, contact, service-area detail, or per-system population, source or violation record.
- Treatment chemical inventories, storage quantities or delivery information tied to a place or organisation.
- Site layouts, distribution or collection system maps, network diagrams, device configurations, credentials, or connectivity information.
- Assessments, rankings or labels of the security or safety weaknesses of real utilities, organisations or facilities.
- Supplier–customer relationships between named companies or sites.
- Contamination methods, information on defeating treatment barriers, safeguards or control systems, exploit or bypass techniques, or procedures for causing service loss, releases or equipment failure.
- Users' private assessment results.

## Enforcement in the system

| Control | Where |
|---|---|
| Regions restricted to nation / region / state; other codes rejected at load | `atlas_ingestion.core.validate_records`, database check constraint |
| Observation entities restricted to industries, series, need categories, water-use categories and *classes* of water system (for example all community water systems in a state) — no facility, utility or individual-system entity type | `sector_core.disclosure.ALLOWED_OBSERVATION_ENTITIES` |
| System-level and facility-level source data (SDWIS inventory, TRI) and county estimates (USGS) aggregated in memory to state and national totals; source rows never stored | `atlas_ingestion.sdwis`, `atlas_ingestion.tri`, `atlas_ingestion.usgs` |
| Minimum cell size of 3 reporting units for platform aggregates (`ATLAS_MIN_CELL_SIZE`) | `sector_core.disclosure.cell_is_disclosable` |
| Source suppression flags preserved; suppressed values are NULL | loader + API |
| Only `published` records with a public classification are served | `public_filter` on every public query |
| Deny-list of sensitive field names stripped from all public responses | `sector_core.disclosure.scrub` |
| Nothing is published automatically; an administrator approves each dataset version | review queue |
| Shared collections limited to an allow-list of public routes | `routers/private.py` |
| Assistant declines hazardous-procedure, offensive, targeting and prompt-injection requests; answers only from published content | `atlas_research.assistant` |
| Simulations accept only bounded abstract parameters; sensitivity limited to defensive levers | `atlas_simulation.models` |

Automated tests in `tests/api` cover each of these.

## Reviewing new data or content

Before approving anything in the review queue, a reviewer should ask: Does it stay at or above state level? Could it be combined with other Atlas data to profile a specific utility, system or site? Does it preserve the source's suppression? Does it describe how to defend rather than how to attack? Is every claim sourced and dated? If any answer is unsatisfactory, reject it; rejected versions are retained but can never be published.

## Reporting a concern

If you believe something in the Atlas could enable harm, or reveals information about a specific utility, facility or organisation, report it to the maintainers privately (see `SECURITY.md`). Content of concern is withdrawn first and assessed second.
