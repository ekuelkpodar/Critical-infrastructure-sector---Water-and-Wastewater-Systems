# Platform integration

The Water and Wastewater Systems Intelligence Atlas is Sector 16 of a planned family of sixteen sector Atlases that share one architecture. This page describes what keeps the water Atlas compatible with the future unified Critical Infrastructure Intelligence platform and with three planned consumers: the Network Dynamics Engine, the Regulatory Intelligence Knowledge Graph and the Autonomous Cyber Defense platform.

Status: the interchange endpoints below are **implemented and tested in this repository**. The consuming platforms do not exist in this repository, so nothing here has been exercised against them; the contract is a proposal that the first integration should confirm or revise.

## What is shared across sector Atlases

| Shared element | Where | Why it matters |
|---|---|---|
| Database schema and table names | `packages/sector-core/sector_core/models.py`, `database/migrations` | The water Atlas keeps the blueprint's table names (`chemicals`, `chemical_families`, `materials`, `safety_controls`, ...) even where the user-facing label differs ("Water Quality Encyclopedia", "Source Waters and Critical Inputs", "Water Safety and Operations"). A platform loader can read every sector with one schema. |
| Sector identity | `sector_core.sectors.SectorConfig`, selected by `ATLAS_SECTOR` (default `water-and-wastewater`) | Sector slug, number, classification roots, headline entities and product name live in one object rather than in route handlers. |
| Sixteen-sector registry | `sectors` table, seeded from `sector_core/sectors.py` | Every Atlas knows all sixteen sectors by the same slugs (`energy`, `chemical`, `dams`, ...), so cross-sector edges from different Atlases join on `sector:<slug>`. |
| Stable entity keys | `prefix:slug`, for example `regulation:safe-drinking-water-act`, `control:network-segmentation`, `threat:ransomware`, `technology:scada` | The knowledge graph, content `related:` lists and the interchange documents all use the same key format. The slugs themselves were planned afresh for water (`data/seeds/content/SLUGS.yaml`): only a handful of control, threat, technology and regulation slugs coincide with the Chemical Atlas, so a unified platform needs a concept crosswalk before it can merge, for example, the two sectors' control libraries. That crosswalk does not exist yet. |
| Observation model | `metric`, `entity_type`, `entity_key`, `region_code`, `period`, dataset version | Statistics from any sector land in the same tables with their own provenance. Water adds the entity types `system_category`, `need_category` and `water_use_category`. |
| Publication and disclosure rules | `sector_core.disclosure`, `public_filter` | State is the finest geography and only published, public-classified records leave the API, in every sector. |
| Design system | `apps/web/src/app/globals.css`, `packages/ui`, `packages/visualizations`, `docs/DESIGN_SYSTEM.md` | Applied Insight branding, colour tokens and chart components are unchanged from the blueprint. |

## Interchange endpoints

All are `GET`, unauthenticated, read-only, and return only published public content. Each response starts with the same envelope:

```json
{ "schema_version": "1.0", "document": "network", "sector": { "slug": "water-and-wastewater", "number": 16, "name": "...", "srma": "..." } }
```

| Endpoint | Intended consumer | Contents |
|---|---|---|
| `/api/v1/platform/manifest` | Unified platform aggregator | Sector identity, product name, classification roots, disclosure constraints, node and edge type counts, published dataset versions, and the paths of the other documents. |
| `/api/v1/platform/network` | Network Dynamics Engine | Nodes (the sixteen sectors plus category-level value-chain nodes) and directed edges in two layers, `cross_sector` and `supply_chain`, each with what is exchanged, confidence, evidence status and sources. Lists the synthetic simulation models. |
| `/api/v1/platform/regulatory-graph` | Regulatory Intelligence Knowledge Graph | Every regulatory instrument with issuing authority, jurisdiction, document type, legal status, last-verified date, version history and official URL, plus all knowledge-graph edges that touch a regulation. |
| `/api/v1/platform/cyber-defense` | Autonomous Cyber Defense platform | Threat categories, defensive controls (with NIST CSF 2.0 function, objective and operational-technology safety note) and technologies, plus the knowledge-graph edges between them. |

Existing endpoints a platform can also use: `/api/v1/graph` and `/api/v1/graph/export` (full knowledge graph), `/api/v1/observations` and `/api/v1/metrics` (statistics with provenance), `/api/v1/data/registry` (sources and dataset versions) and `/openapi.json`.

## Deliberate limits

- **Edges are unweighted.** `weight` is always `null` in the network document because no quantities (input-output accounts, flows, volumes) are ingested. A dynamics engine must supply its own parameters or run on the synthetic models; it must not read uniform edges as equal strength.
- **No real networks.** The network is sector-to-sector and category-to-category. There are no utilities, facilities, pipes, control-system topologies or addresses, and the simulations run on fictional systems.
- **The cyber-defense document is a catalogue, not telemetry.** It contains no indicators of compromise, detections, vulnerabilities of specific products in specific places, or anything about a real organisation. An autonomous defense system can use it to label and explain actions, not to decide them.
- **Regulatory content is a summary with a verification date.** Legal status was last verified on the date carried by each record; a consumer should surface that date and re-verify before relying on it.
- **Versioning.** `schema_version` is `1.0`. Additive changes keep the major version; removing or renaming a field increments it.

## Adding another sector

1. Add a `SectorConfig` in `sector_core/sectors.py` and select it with `ATLAS_SECTOR`.
2. Replace `data/seeds/sources.yaml`, `taxonomy.yaml`, `relationships.yaml` and the content YAML; plan slugs in `data/seeds/content/SLUGS.yaml` and validate with `scripts/check_content.py`.
3. Write ingestion adapters for the sector's public datasets and register any new observation entity types in `sector_core.disclosure`.
4. Update navigation (`apps/web/src/lib/nav.ts`), sector-specific pages and the overview KPI specification in `routers/public.py`.

Honest note: steps 3 and 4 are real work. The overview KPI list, the atlas region panel and several page components are still sector-specific code, not configuration.
