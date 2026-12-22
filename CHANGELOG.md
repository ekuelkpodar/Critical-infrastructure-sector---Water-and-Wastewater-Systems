# Changelog

## 0.1.0 — 2026-12-20 (unreleased)

First working version, built on the Chemical Intelligence Atlas architecture and adapted for sector 16.

### Added
- FastAPI backend, Alembic migration, SQLite and PostgreSQL support and the `atlas` CLI, with the database schema kept identical to the Chemical Intelligence Atlas for platform compatibility.
- Ingestion adapters for EPA SDWIS, EPA DWINSA, EPA CWNS, USGS water use, EPA TRI, Census County Business Patterns, BLS, PubChem and OpenAlex, with validation, versioned snapshots and a review queue.
- State-only disclosure rules for water: no system-level identifiers or attributes, minimum cell size, and complementary suppression so withheld SDWIS cells cannot be derived by subtraction.
- Seed content: 64 substances in 18 groups, 48 security controls, 36 technologies, 15 threat categories, 20 water safety topics, 36 guidance topics, 20 incident case studies, 40 regulatory entries, 47 organisations, 26 courses; knowledge graph of 693 nodes and 7,596 edges.
- Next.js application with 39 modules, including the interactive water lifecycle, drinking water, wastewater, water resources, consumption and infrastructure economics pages.
- Platform interchange endpoints under `/api/v1/platform/` and `docs/PLATFORM_INTEGRATION.md`.
- 185 API tests, 12 unit tests and 102 end-to-end tests.

### Not included
- See "Data sources" and "Known limitations" in `IMPLEMENTATION_PLAN.md`.
