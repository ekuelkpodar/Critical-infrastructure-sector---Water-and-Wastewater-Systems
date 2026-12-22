# Working in this repository

Water and Wastewater Systems Intelligence Atlas ("Water Intelligence Atlas"; CISA critical infrastructure sector 16 of 16): FastAPI + SQLAlchemy backend (uv workspace), Next.js frontend (pnpm workspace). Read `ARCHITECTURE.md` for the design and `IMPLEMENTATION_PLAN.md` for what is done, pending and blocked — keep that file current when you change scope.

## Commands

```bash
pnpm setup                      # install everything, migrate, seed
pnpm dev:api / pnpm dev:web     # run locally (8000 / 3000)
uv run atlas --help             # migrate, seed, ingest, review, set-role, serve
uv run atlas ingest <adapter>   # sdwis | dwinsa | cwns | usgs | tri | cbp | bls | pubchem | openalex
pnpm test:api                   # pytest (add ATLAS_TEST_DATABASE_URL=postgresql://... for PostgreSQL)
pnpm test:web                   # vitest
pnpm test:e2e                   # playwright (reuses running servers; uses system Chrome locally)
pnpm typecheck; uv run ruff check .
uv run python scripts/check_content.py         # validate seed content (must report 0 problems)
uv run python scripts/generate_data_docs.py    # regenerate DATA_SOURCES.md / DATA_DICTIONARY.md
```

## Rules that are not negotiable

These come from the product's purpose and are enforced in code and tests. Do not weaken them to make a feature easier.

1. **Never invent a statistic.** Numbers enter only through an ingestion adapter or a manually transcribed, cited snapshot. If data is missing, the UI says so (`not_available`, an em dash) — never 0, never an estimate. No placeholder data to make a page look complete.
2. **Every observation keeps its own period, source and dataset version.** New data is a new version; never update observations in place. Do not merge different programs (for example the drinking water and clean watersheds needs surveys, or SDWIS and USGS population figures) into one series.
3. **State is the finest geography.** No facility-level rows, coordinates, addresses, inventories, layouts, network details or security posture of real sites or organisations — not in the database, API, graph, search index, exports or assistant. No public-water-system-level or utility-level records either: no PWSID, system names, addresses or contacts. SDWIS is aggregated to state totals in memory and cells built from fewer than three systems are suppressed. The loader and `sector_core.disclosure` enforce this; extend the tests in `tests/api` if you add a data path.
4. **Public output = `status == "published"` and a public classification.** Use `public_filter(...)` on every public query. Fresh ingests are `validated` and wait in the review queue; only an administrator publishes.
5. **Private assessments stay private.** Owner-only access, never in search, graph, exports, collections, assistant context, analytics or the audit log detail.
6. **Safety and security content is defensive and educational.** No contamination methods, no information on defeating treatment barriers or control systems, no exploit or bypass methods, no incident-causing procedures, and nothing that ranks or targets real utilities. Simulations run on fictional systems and sensitivity analysis varies defensive levers only.
7. **Regulatory claims carry a status and a verification date.** Several drinking water rules (PFAS, lead and copper, perchlorate) have pending proposals, and the CIRCIA reporting rule was not final when last verified (2026-12-20); re-verify before changing any legal-status text. Summarise standards; do not reproduce them.
8. **No dead controls.** A button either works or is not rendered. Planned features are listed as planned.
9. Secrets live in `.env` (git-ignored). The app must stay fully usable with no API keys.

## Conventions

- Content is YAML under `data/seeds/content/` (format in `FORMAT.md`). Content slugs are planned in `data/seeds/content/SLUGS.yaml` and validated by `scripts/check_content.py`. The seed loader is idempotent and reports dangling references as warnings (the test suite requires zero).
- Sector identity comes from `sector_core.sectors.current_sector()`; do not hard-code the sector name, NAICS roots or dataset slugs elsewhere.
- The database table names `chemicals`, `chemical_families` and `materials` are kept deliberately for compatibility with the unified 16-sector platform. Here they hold the Water Quality Encyclopedia substances, substance groups, and source waters and critical inputs; the public routes are `/substances`, `/water-safety` and `/lifecycle`.
- API routes: `routers/public.py` (read-only, published data), `interactive.py` (simulations, assistant), `private.py` (auth, assessments, collections, admin). State-changing routes need the session cookie **and** the `X-CSRF-Token` header.
- Frontend: server components fetch through `src/lib/api.ts`; client components use `useApi` / `apiSend` from `src/lib/client.ts`. View state that should be shareable goes in the URL via `useUrlState`.
- Charts go through `packages/visualizations` (`EChart` wrapper: theme-aware, table view, CSV/SVG/PNG export). Colours come from CSS variables in `apps/web/src/app/globals.css`; do not hard-code series colours. One y-axis per chart.
- Missing values: `formatValue(null)` renders an em dash. Keep it that way.
- `apps/web/AGENTS.md` is generated by Next.js, not project guidance.
