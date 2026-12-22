# Water and Wastewater Systems Intelligence Atlas

**Understanding, Visualizing and Protecting America's Water Infrastructure** · Applied Insight · Sector 16 of the 16 U.S. critical infrastructure sectors

A working web application for learning about the U.S. Water and Wastewater Systems Sector: how water is sourced, treated, delivered, used, collected and returned; how the sector is distributed across the states; what it costs to maintain; how it connects to other sectors; and how organisations keep it safe, secure and resilient. It is built for students, operators, engineers, defenders, researchers and policymakers.

It is deliberately **not** a utility directory or a reconnaissance tool: there are no public-water-system or facility records, identifiers, locations, network details or security assessments of real organisations anywhere in it. State is the finest geography. See [DISCLOSURE_POLICY.md](DISCLOSURE_POLICY.md).

It is built on the same architecture, design system and database schema as the [Chemical Intelligence Atlas](https://github.com/ekuelkpodar/Critical-infrastructure-sector---Chemical), so both can be combined in a unified 16-sector platform. See [docs/PLATFORM_INTEGRATION.md](docs/PLATFORM_INTEGRATION.md).

![National overview: KPI cards with period, scope, source and verification date](docs/screenshots/overview.png)

## Screenshots

All screenshots are of the running application with the data committed in this repository. Regenerate them with `node scripts/capture-screenshots.mjs` while the app is running.

| | |
|---|---|
| **Water lifecycle** — interactive source-to-tap, drain-to-river and urban water cycle diagrams.<br>![Water lifecycle](docs/screenshots/lifecycle.png) | **Geographic atlas** — state-level choropleth, ranking and accessible table. No system or facility locations.<br>![Geographic atlas](docs/screenshots/atlas.png) |
| **Drinking water** — systems, population served and 20-year infrastructure need, each with its source.<br>![Drinking water](docs/screenshots/drinking-water.png) | **Water quality encyclopedia** — contaminants and treatment chemicals with identifiers and regulatory context.<br>![Substance profile](docs/screenshots/substance.png) |
| **Knowledge graph** — guided paths through categories; every relationship carries its source.<br>![Knowledge graph](docs/screenshots/graph.png) | **Cross-sector dependencies** — what water needs from, and provides to, the other fifteen sectors.<br>![Cross-sector dependencies](docs/screenshots/cross-sector.png) |
| **Cyber defense library** — 48 defensive controls organised by NIST CSF 2.0 function.<br>![Cyber defense control library](docs/screenshots/cyber-defense.png) | **Water safety** — the multiple-barrier approach, bow-tie and layers of protection, explained visually.<br>![Water safety](docs/screenshots/water-safety.png) |
| **Simulation laboratory** — seeded models of fictional systems with uncertainty bands and sensitivity analysis.<br>![Simulation laboratory](docs/screenshots/simulation.png) | **Maturity self-assessment** — private, 13 domains, radar profile and improvement roadmap.<br>![Security maturity self-assessment](docs/screenshots/assessment.png) |
| **Regulatory library** — each entry carries a legal status and the date it was verified.<br>![Regulatory library](docs/screenshots/regulations.png) | **Learning academy** — 26 courses with quizzes and progress tracking.<br>![Learning academy](docs/screenshots/academy.png) |

Light and dark themes are both supported ([overview in the light theme](docs/screenshots/overview-light.png)). More: [wastewater lifecycle](docs/screenshots/lifecycle-wastewater.png), [infrastructure economics](docs/screenshots/economy.png), [supply chain](docs/screenshots/supply-chain.png).

## What is in it

39 modules in seven groups.

| Area | Modules |
|---|---|
| Explore | National overview (KPIs with full provenance), interactive water lifecycle, sector ecosystem, state-level geographic atlas, knowledge graph, cross-sector dependencies |
| Water systems | Drinking water, wastewater, water resources, stormwater, reuse, desalination, biosolids and resource recovery, decentralized systems, NAICS taxonomy, water quality encyclopedia (64 substances in 18 groups), 20 generic facility types, 47 organisations |
| Intelligence | Supply chain (category level), source waters and critical inputs, national statistics explorer, water consumption (USGS), infrastructure economics, environment (EPA TRI aggregates) |
| Security and safety | 36 technologies (IT/OT), 15 cyber threat categories, 48 defensive controls by NIST CSF 2.0 function, physical security, water safety and operations, 20 incident case studies, 40 regulatory entries (with legal status and verification date), emergency preparedness, resilience, a private maturity self-assessment |
| Research and simulation | Four simulation models of fictional systems with sensitivity analysis, research index (OpenAlex), emerging technologies |
| Learn | 26 courses with quizzes and progress tracking, reports and shareable collections, a cited assistant |
| Data and administration | Source registry, datasets, pipeline, review queue, roles, audit log, platform interchange endpoints |

Real data loaded today, all at national or state level: EPA SDWIS public water system inventory (aggregated in memory, small cells suppressed), EPA Drinking Water Infrastructure Needs Survey (7th), EPA Clean Watersheds Needs Survey 2022, USGS water use 2015, EPA TRI (aggregated), Census County Business Patterns, BLS price and employment series, PubChem properties, OpenAlex publications. What is **not** loaded (violations, NPDES permits, water-quality assessments, utility finances and rates, lead service line counts, water use after 2015) is listed in [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) and shown in the app as "not available" rather than estimated.

## Quick start

Requirements: [uv](https://docs.astral.sh/uv/) (it installs Python 3.11 for you), Node 22 and pnpm.

```bash
pnpm setup        # uv sync, pnpm install, create the database, load seeds and data snapshots
pnpm dev:api      # terminal 1 - API on http://127.0.0.1:8000  (docs at /api/docs)
pnpm dev:web      # terminal 2 - web app on http://localhost:3000
```

No configuration is needed: the default database is a SQLite file at `data/atlas.db` and all data comes from snapshots committed under `data/seeds/`. To use PostgreSQL, or an AI model for the assistant, copy `.env.example` to `.env`.

```bash
ATLAS_DATABASE_URL=postgresql://localhost/atlas uv run atlas migrate && uv run atlas seed
docker compose up --build      # PostgreSQL + API + web (see infrastructure/README.md for its status)
```

To get an administrator account, set `ATLAS_BOOTSTRAP_ADMIN_EMAIL` before registering with that address, or run `uv run atlas set-role <email> administrator`.

## Tests

```bash
pnpm test:api     # 185 pytest tests: rules, adapters, API, auth, privacy isolation (SQLite; set ATLAS_TEST_DATABASE_URL for PostgreSQL)
pnpm test:web     # 12 Vitest unit tests
pnpm test:e2e     # 102 Playwright tests: every route, key flows, axe accessibility (light and dark), mobile
pnpm typecheck && uv run ruff check .
```

## Repository layout

```
apps/api            FastAPI application, CLI (`atlas`), seed loader
apps/web            Next.js application (App Router)
packages/sector-core   settings, database models, publication workflow, disclosure rules, sector registry
packages/ui, types, visualizations   shared React primitives, TypeScript contracts, chart/map/graph/molecule components
services/ingestion  source adapters and validation      services/analytics   observation queries, assessment scoring
services/knowledge-graph  graph builder                 services/simulation  simulation models
services/research   search index and assistant
data/seeds          registry, content (YAML) and dated data snapshots      data/synthetic  fictional examples
database/migrations Alembic migrations                   database/schemas    exported PostgreSQL schema
tests/api, tests/e2e    automated tests                  infrastructure      Dockerfiles
docs                design system, platform integration contract, screenshots and the project page (docs/index.html)
```

## Documentation

[ARCHITECTURE.md](ARCHITECTURE.md) · [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) (status of everything, including what is unfinished) · [METHODOLOGY.md](METHODOLOGY.md) · [DATA_SOURCES.md](DATA_SOURCES.md) · [DATA_DICTIONARY.md](DATA_DICTIONARY.md) · [DISCLOSURE_POLICY.md](DISCLOSURE_POLICY.md) · [SECURITY.md](SECURITY.md) · [PRIVACY.md](PRIVACY.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CHANGELOG.md](CHANGELOG.md) · [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md) · [docs/PLATFORM_INTEGRATION.md](docs/PLATFORM_INTEGRATION.md)

## Important notices

Educational and research use. Not legal, safety, public-health, security or compliance advice, and not a substitute for your utility's or regulator's guidance. The written content has not had expert or legal review. Statistics are dated observations from the cited sources with the limitations stated beside them; verify against the source before relying on a figure. The maturity self-assessment is a platform-specific educational tool, not an EPA, CISA, NIST or AWWA assessment or a regulatory determination.
