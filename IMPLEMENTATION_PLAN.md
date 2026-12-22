# Implementation plan and status

Source of truth for what is **done and tested**, **done but not fully tested**, **pending** and **blocked**. Last updated 2026-12-20.

Legend: ✅ implemented and covered by automated tests · 🟡 implemented, checked by hand or only partly tested · ⬜ not implemented · ⛔ blocked on something external.

## Where the requirements came from

The request named a specification file, `Water-and-Wastewater-Atlas-Claude-Code.md`. **That file was not in the repository** (the repository was empty), on any remote branch, or anywhere else it could be looked for. This implementation therefore follows the written request and the Chemical Intelligence Atlas, which the request named as the architectural, visual and functional blueprint. If the specification is added later, compare it against this document; anything it asks for that is not listed here has not been built.

## Verification performed (2026-12-20)

| Check | Result |
|---|---|
| `uv run pytest tests/api` on SQLite | 185 passed |
| `pnpm test:web` (Vitest) | 12 passed |
| `pnpm test:e2e` (Playwright, Chromium) | 102 passed: every route renders without errors; user flows (overview provenance, search, lifecycle URL state, assessment, assistant refusal, platform documents); axe WCAG 2.2 AA scans in light and dark themes; mobile layout checks and the navigation drawer. |
| `pnpm typecheck`, `uv run ruff check .` | clean |
| `next build` with the API unreachable | succeeds |
| `scripts/check_content.py` | 17 files, 0 problems |
| `atlas migrate` + `atlas seed` on an empty database | 0 warnings, 0 dangling references |
| Data sanity against the publishers' own totals | See "Data sources" below |
| Manual review of screenshots | Overview, atlas, lifecycle, economics; light and dark |

**Not verified:** PostgreSQL (the suite was run on SQLite only); GitHub Actions CI (nothing has run on a runner yet); Docker images and `docker compose up`; Firefox and Safari; real assistive technology; the generative assistant path (no API key configured, so only retrieval and the request screen are tested); load or performance testing; the interchange endpoints against the unified platform, Network Dynamics Engine, Regulatory Intelligence Knowledge Graph or Autonomous Cyber Defense platform, none of which exist in a form that could be tested against.

## Data sources

All verified reachable and ingested on 2026-12-20 unless noted. Every observation keeps its period, source and dataset version.

| Dataset | Status | What is loaded | Checked against |
|---|---|---|---|
| EPA SDWIS (Envirofacts) | ✅ | Active public water systems and population served by type, size, owner and source; state and U.S. | 143,024 active systems; 49,342 community systems. System rows are aggregated in memory and never stored. 152 state cells suppressed (94 small cells, 58 complementary) |
| EPA DWINSA, 7th assessment | ✅ | 20-year drinking water need by state, category and system size | U.S. total $629.06 billion |
| EPA CWNS 2022 | ✅ | Clean water need by state; national summary transcribed by hand from the report to Congress | $630.1 billion; 17,544 treatment works |
| USGS water use 2015 | ✅ | Withdrawals by category, state and U.S. (county rows summed, not stored) | 321,672 Mgal/d total; 38,999 public supply |
| EPA TRI | ✅ | Releases to water and transfers to treatment works, state and U.S. aggregates | 2023: 6,688 facilities reporting |
| Census County Business Patterns | ✅ | NAICS 2213 and related industries. Private employers only | 2023: 5,210 establishments |
| BLS (CPI, CES) | ✅ | Water and sewerage price index; private-sector employment | Series returned by the API |
| PubChem | ✅ | Properties for 55 substances | — |
| OpenAlex | ✅ | 60 recent sector publications | — |
| SDWIS violations and enforcement | ⬜ | Shown as not available | |
| EPA ECHO / NPDES discharge monitoring | ⬜ | Shown as not available. Would need aggregation rules before any use | |
| EPA ATTAINS water-quality assessments | ⛔ | Needs an api.data.gov key | |
| USGS water use after 2015 | ⬜ | The newer USGS model-based estimates are a different program and must not be merged with the 2015 compilation | |
| Utility finances, rates, total workforce, lead service line counts | ⬜ | No state-level public dataset was loaded; shown as not available | |
| cisa.gov pages | ⛔ | Returned HTTP 403 to automated requests; CISA items are cited but were not re-read | |

The overview shows 21 KPIs and lists 8 indicators as not available.

## What is built

| Area | Status |
|---|---|
| Monorepo, settings, CLI, schema and migration (unchanged from the blueprint for platform compatibility), publication workflow, roles, disclosure layer | ✅ |
| Sector registry: sector 16, EPA as SRMA, selected through `ATLAS_SECTOR` | ✅ |
| Source registry (92 sources, 11 datasets, 21 metrics) and idempotent seed loader | ✅ |
| Ingestion adapters: sdwis, dwinsa, cwns, usgs, tri, cbp, bls, pubchem, openalex, with validation, snapshots and review queue | ✅ |
| Complementary suppression for SDWIS breakdowns | ✅ |
| National overview, statistics explorer, CSV export with provenance | ✅ |
| Drinking water, wastewater and water resources pages; five further segment pages | ✅ |
| Interactive water lifecycle (three diagrams, URL state, keyboard operable, list alternative) | ✅ |
| Water consumption, infrastructure economics, environment | ✅ |
| Geographic atlas: state choropleth, ranking, region panel, accessible table | ✅ |
| Taxonomy (58 NAICS entries), ecosystem (20 categories), 20 facility types, 47 organisations, 18 source waters and inputs | ✅ |
| Water quality encyclopedia: 64 substances in 18 groups | ✅ (3D viewer 🟡 manual) |
| Knowledge graph: 693 nodes, 7,596 edges, guided paths, filters, list view, export | ✅ |
| Supply chain (category level) and cross-sector dependencies (15 sectors, with direction) | ✅ |
| Security and safety: 36 technologies, 15 threat categories, 48 controls, physical security, 20 water safety topics, 20 incident case studies, 36 guidance topics | ✅ |
| Regulatory library: 40 entries, each with legal status and verification date | ✅ |
| Simulation laboratory: four models of fictional systems, seeded, with sensitivity on defensive levers | ✅ |
| Research index, emerging technologies | ✅ |
| Academy: 26 courses with quizzes and progress | ✅ |
| Assistant: cited retrieval, request screen that refuses harmful requests | ✅ retrieval and screen · 🟡 generative path |
| Private maturity self-assessment (13 domains, 52 practices), accounts, collections, reports, administration, audit log | ✅ |
| Platform interchange: `/api/v1/platform/{manifest,network,regulatory-graph,cyber-defense}` | 🟡 implemented and tested here; no consumer exists yet |
| CI workflow, Docker Compose, Dockerfiles | 🟡 written, not run |
| GitHub Pages project page (`docs/index.html`) | 🟡 written; Pages is not enabled for this repository |

## Known limitations

- **No expert or legal review.** All written content (substance profiles, regulations, incidents, courses, controls) was drafted for this project. Regulatory status was checked against EPA and Federal Register pages on 2026-12-20, but several pages refused automated requests, and the following were written without a successful fetch of the primary source: some incident details (Walkerton figures, the Kansas and Pennsylvania cases, attribution of the Texas incidents), edition dates of AWWA, ISA and NSF standards, the CISA performance goals version, the litigation status of the PFAS and lead rules, about twenty organisation websites, and two reported company renamings and one pending merger among investor-owned utilities. Treat these as needing confirmation.
- **Course text is written from general knowledge** and cites sources by name; it was not checked line by line.
- **Slugs are not shared with the Chemical Atlas.** Only a handful coincide, so combining the two graphs needs a concept crosswalk that does not exist yet. See `docs/PLATFORM_INTEGRATION.md`.
- **`/observations` can return two programs for one metric and entity** (NAICS 2213 employment from BLS and from Census). Each row is labelled with its dataset and the app never plots them together, but an API consumer must filter by dataset.
- **Graph and search index have their own publication state.** They are rebuilt on seed and review events; changing a record's status directly in the database does not remove it from the graph until a rebuild. No in-app action does this today.
- **The assistant's request screen is a keyword heuristic,** not a classifier. It is tested on 49 phrasings and will have both false refusals and misses.
- The BLS employment KPI carries a floating-point artefact in the stored value (64,599.99…); it is displayed rounded.
- `pnpm types:generate` refreshes `packages/types/openapi.json` but the TypeScript step fails (openapi-typescript 7 does not run on the installed TypeScript 7), so `src/openapi.d.ts` is whatever the blueprint shipped. The hand-written contracts the app uses are type-checked.
- A `bls-ppi` source is registered but no producer price data is loaded.
- Table names `chemicals`, `chemical_families` and `materials` are kept for platform compatibility and hold water content.

## Next steps, in priority order

1. Expert review of substances, regulations and incident case studies; legal review of status text.
2. Run the suite on PostgreSQL and in CI; build and run the Docker images.
3. SDWIS violations and ECHO aggregates, with disclosure rules agreed first.
4. ATTAINS (needs a key), the newer USGS water use estimates as a separate series.
5. A concept crosswalk and shared controlled vocabulary across sector atlases.
6. Rebuild graph and search index on any status change.
