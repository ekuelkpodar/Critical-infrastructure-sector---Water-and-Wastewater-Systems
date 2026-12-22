# Architecture

## Shape of the system

```
Browser ──► Next.js (apps/web, port 3000) ──/api/* rewrite──► FastAPI (apps/api, port 8000) ──► PostgreSQL or SQLite
              server components fetch the API;                 routers: public / interactive / private
              client components call /api through the rewrite  services: ingestion, analytics, knowledge-graph, simulation, research
```

The browser only ever talks to the web origin; Next.js proxies `/api/*` to the API. That keeps cookies first-party, lets the Content-Security-Policy stay at `connect-src 'self'`, and means there is one public hostname.

## Backend

| Package | Responsibility |
|---|---|
| `packages/sector-core` | Settings (`ATLAS_*` env), SQLAlchemy models (49 tables, 4 views), engine/session, **publication workflow** (`publication.py`), **disclosure rules** (`disclosure.py`), sector registry (`sectors.py`) |
| `services/ingestion` | One adapter per source (`sdwis`, `dwinsa`, `cwns`, `usgs`, `tri`, `cbp`, `bls`, `pubchem`, `openalex`). Each has a pure `parse_*` function and a `fetch()` that returns a `Snapshot`. `core.py` validates records and loads a snapshot as an immutable dataset version |
| `services/analytics` | Observation queries with provenance (`observations.py`), assessment scoring (`assessment.py`) |
| `services/knowledge-graph` | Builds graph nodes and edges from published content at seed time; every edge carries source, evidence, confidence and review date |
| `services/simulation` | Four seeded models (Monte Carlo, system dynamics, network, discrete-event) plus one-at-a-time sensitivity over defensive levers |
| `services/research` | In-process TF-IDF search index over published content; the assistant (request screening → retrieval → extractive answer, or a generated answer when an API key is configured) |
| `apps/api` | FastAPI app, routers, auth/session/CSRF/rate-limit dependencies, the `atlas` CLI, the idempotent seed loader |

### Data model in one paragraph

Reference content (industries, substances, facility types, controls, regulations, incidents, courses, …) lives in typed tables that share a `PublishMixin` (`status`, `classification`, `last_verified`, `source_refs`). All statistics live in **one fact table**, `statistical_observations`: metric × entity × region × period → value, with unit, suppression status, quality flag, coverage note, and foreign keys to the **dataset version** and **source** it came from. Loading new data creates a new `dataset_versions` row; nothing is updated in place, and public queries serve the latest *published* version of each dataset. Four SQL views (`economic_indicators`, `production_statistics`, `trade_statistics`, `environmental_statistics`) expose a flat, public-only picture, one per metric domain; the names are shared with the other sector Atlases, and `trade_statistics` is empty here because no trade-domain metric is defined for this sector. See `DATA_DICTIONARY.md`.

Some table names are inherited from the unified 16-sector platform and kept for compatibility: `chemicals` holds the Water Quality Encyclopedia substances (contaminants, treatment chemicals and parameters), `chemical_families` the substance groups, and `materials` the source waters and critical inputs. The public routes use the water names (`/substances`, `/water-safety`, `/lifecycle`).

### Why one fact table

It makes provenance uniform (every number answers "what, where, when, from whom, which version, with what caveats" the same way), makes "missing" a first-class state (NULL value + suppression status), and lets a new dataset appear across the dashboard, atlas, explorers and CSV export without new endpoints.

### Public / private separation

- Public routers apply `public_filter(Model)` (`status == 'published'` and a public classification) to every query and run responses through `scrub()`, which strips a deny-list of field names (coordinates, addresses, facility and public-water-system identifiers and names, contact fields, and similar) as defence in depth.
- Private data (`user_profiles`, `user_sessions`, `private_assessments`, `assessment_responses`, `saved_views`) is only reachable through `routers/private.py`, always filtered by the session's user id. The search index, knowledge graph, exports and assistant are built exclusively from published public tables and cannot reach private tables.
- Shared collections store *paths*, validated against an allow-list of public routes on write and again on read.

### Ingestion pipeline

Source discovery (registry YAML) → ingestion (rate-limited download with retries and checksums) → validation (known metric, permitted region and entity type, unit, sign, duplicates, missing-vs-suppressed) → normalisation → aggregation (SDWIS system rows, TRI facility rows and USGS county rows are summed to state and nation in memory and discarded) → disclosure review (small cells suppressed) → storage as a new version (`validated`) → review queue → publication by an administrator. Snapshots committed in `data/seeds/snapshots/`, and the manually transcribed, cited figures in `data/seeds/manual_observations.yaml`, are loaded as published by `atlas seed`, so a fresh clone works offline.

## Frontend

- **Next.js App Router**, React server components for data pages, client components for explorers. All pages render on request (`dynamic = "force-dynamic"`) with a 30-second fetch cache, so the build needs no API and no statistic is baked into a build.
- `packages/ui` — primitives (cards, badges, callouts, tables, provenance card, states). `packages/visualizations` — `EChart` (theme-aware, table view, CSV/SVG/PNG export), `ChoroplethMap` (MapLibre with a bundled state geometry: no tile server, no external requests), `GraphView` (Cytoscape), `MoleculeViewer` (3Dmol). `packages/types` — API contracts.
- `src/lib/nav.ts` is the single source of truth for the 7 groups and 39 modules (sidebar, breadcrumbs, browse pages, command palette, tests).
- Shareable state lives in the URL (`useUrlState`); guest bookmarks, course progress and guest assessments live in `localStorage` and never leave the browser.
- Generic content modules are built from two components: `Library` (searchable, faceted list) and `ContentDetailPage` (sections, sources, related records from the knowledge graph).

## Extending to another sector

Sector identity is data, not code: `sector_core/sectors.py` holds the registry of 16 sectors and a `SectorConfig` per implemented sector; `ATLAS_SECTOR` selects one (default `water-and-wastewater`) and code reads it through `current_sector()`. Content, metrics, datasets and sources are all seed files. A second sector needs its own seed directory, adapters for its sources and (where needed) module pages; the schema, workflow, disclosure layer, graph builder, search, assistant, simulations framework and UI kit are sector-neutral. This repository ships content, datasets and adapters for the Water and Wastewater Systems sector (sector 16) only; the chemical `SectorConfig` and the inherited table names are kept so the code stays compatible with the unified platform.

## Technology choices and deviations from the brief

Used as recommended: Next.js, React, TypeScript, Tailwind, Lucide, ECharts, Cytoscape, MapLibre, 3Dmol, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL, Docker Compose, GitHub Actions, Pytest, Vitest, Playwright.

Deliberately not used (yet), and why:

| Recommended | Decision |
|---|---|
| shadcn/ui, TanStack Table, React Flow, D3 | A small in-house kit (`packages/ui`) and ECharts cover the current needs with fewer dependencies. The Sankey and flow views use ECharts; the sortable table is ~100 lines |
| Redis, Celery/queue | Ingestion is a CLI command; the rate limiter is in-process. Needed only when the API runs as several processes |
| pgvector / embeddings | Search and retrieval use an in-process TF-IDF index, which works with no API key and no extension. Adequate for the current corpus of a few hundred content records |
| Neo4j | The graph (693 nodes, 7,596 edges after seeding) is stored relationally and served by Cytoscape |
| PostGIS, DuckDB, Polars | State-level choropleths need no spatial database; data volumes are small |
| Object storage | Snapshots are JSON files in the repository |

These are recorded as pending options in `IMPLEMENTATION_PLAN.md`, not as completed work.
