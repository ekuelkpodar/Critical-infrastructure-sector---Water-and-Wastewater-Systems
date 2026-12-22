# Methodology

## Principles

1. **Observed, dated, sourced.** Every statistic is an observation published by a named source for a stated period. The Atlas stores it with that period and never relabels it as "current".
2. **No invention.** The platform does not estimate, interpolate, forecast or back-fill missing values. An indicator without verified data is shown as *not available*, with the reason.
3. **Missing is not zero.** A withheld or absent value is stored as NULL with a suppression status and is rendered as a dash, excluded from totals and rankings, and drawn in a separate "no data" colour on maps.
4. **Like with like.** Figures from different programs are never combined into one series, even when they share a name.

## Indicators and their caveats

- **Public water systems and population served (EPA SDWIS inventory, via Envirofacts).** Counts of active public water systems and the population they report serving, by system type and, for community water systems, by primary source, owner type and size class. It is an inventory snapshot on the retrieval date, not an annual statistic. "State" means the primacy agency that oversees the system. Population served is self-reported and double-counts people served by more than one system, so all-system totals exceed the resident population. System-level rows are aggregated in memory; no system identifier, name, address or contact is stored.
- **Drinking water infrastructure need (EPA 7th DWINSA).** A survey-based estimate of 20-year capital need (2021–2040) in January 2021 dollars, by state, type of need and system size. It is not a budget, a funding gap or a spending forecast.
- **Clean water infrastructure need (EPA 2022 CWNS).** State totals and per-person values are read from the Report to Congress; the national figures by category, the number of publicly owned treatment works and the population they serve are transcribed manually from EPA's survey summary and stored as a separate dataset. Needs are reported voluntarily by states and are in January 2022 dollars. **The two needs surveys are never added together or drawn as one series**: different law, scope, year and dollar basis.
- **Water use (USGS, 2015).** Withdrawals by category of use and by source, public-supply deliveries to homes and population served, in million gallons per day or persons. County estimates are summed to state and national totals; 2015 is the latest complete national compilation loaded and is always labelled as such. Withdrawals are not consumptive use.
- **Toxics Release Inventory (EPA), 2019–2023.** Sums of surface-water discharges and transfers to publicly owned treatment works reported by facilities in all TRI-reporting industries, with the number of reporting facilities. TRI covers listed chemicals above reporting thresholds from covered facilities; it is not a complete inventory of pollution. **A reported quantity is not a measure of exposure, toxicity, risk, environmental damage or legal violation**: chemicals differ greatly in hazard, and discharges include permitted and treated releases. The Atlas publishes state and national totals only and makes no statement about any community, facility or utility.
- **Establishments, employment, payroll (County Business Patterns), 2017–2023.** Establishments with paid employees, mid-March employment and annual payroll for NAICS 2213, 22131, 22132, 22133 and 23711. CBP excludes most government establishments, and most water and wastewater utilities are government-owned, so these figures describe **private employers only** and greatly understate the sector. CBP applies noise infusion and withholds some cells; source flags are preserved. Dollar values are nominal.
- **Consumer prices and monthly employment (BLS).** CPI series for water and sewerage maintenance, for water, sewer and trash collection services, and for all items; CES employment for NAICS 2213 (private sector). Index levels are relative to each series' base period and are not comparable across series; an index is not a price or a bill. Recent months are preliminary and are revised by BLS; each refresh is a new dataset version.
- **Substance properties (PubChem).** Molecular formula, molecular weight, identifiers and a structure record for the 55 encyclopedia substances that have a PubChem compound record. These are computed properties, not measurements.

Not loaded, and therefore shown as unavailable rather than estimated: SDWIS violations and enforcement, NPDES / ECHO discharge monitoring, ATTAINS water-quality assessments (an adapter is planned and will need an api.data.gov key), utility finances and rates, total (public plus private) workforce, water use after 2015, and lead service line counts.

## Disclosure control

State is the finest geography. Platform-computed cells built from fewer than three reporting units are suppressed (94 state cells in the SDWIS inventory snapshot and 6 in the TRI snapshot currently loaded); cells withheld by the source stay withheld. No public-water-system-level, utility-level or facility-level record is stored. No complementary-suppression analysis is performed beyond this rule, which is a known limitation recorded in the plan.

## Content

Explanatory content (substances, facility types, technologies, controls, water safety practices, regulations, incidents, courses) is original summary text written for the Atlas, each record citing registry sources. Incident case studies report findings from official investigations and public records and separate documented facts from unknowns. Regulatory entries record a legal status and the date it was last verified; several drinking water rules have pending proposals, so that date matters. Substance identifiers and computed properties come from PubChem.

## Knowledge graph

Nodes are published records and categories; edges are derived from the cross-references in the seed content. Each edge stores its source, an evidence statement, a confidence level, a verification status and a review date. Supply-chain and cross-sector edges link **categories** (of organisation, input and sector), never named utilities or sites, labelled *documented*, *widely accepted* or *illustrative*; widths in diagrams are uniform because no flow quantities are loaded.

## Simulations

All four models are synthetic teaching models on fictional systems with abstract units. Results depend on the stated assumptions, are reproducible from the seed, and are labelled synthetic in the UI and in exports. Monte Carlo outputs show the median with a 5th–95th percentile band. Sensitivity analysis varies defensive levers one at a time; the models do not search for damaging scenarios and cannot be pointed at real utilities or facilities.

## Maturity self-assessment

Thirteen domains, four practices each, rated 0–5 (0 = not assessed). A domain score is the mean of its **rated** practices; unrated practices are excluded rather than counted as zero. The overall score is the mean of rated domains. The roadmap lists practices at level 1 ("Now"), level 2 ("Next") and levels 3 or 4 without confirmed evidence ("Later"). The baseline shown on the radar chart (level 3) is illustrative. This is an educational instrument designed for this platform; it is not an EPA, CISA, NIST or AWWA assessment, not a risk and resilience assessment or emergency response plan certification under America's Water Infrastructure Act, and not evidence of regulatory compliance.

## Assistant

Requests are screened for unsafe or out-of-scope intent, then answered from the top-ranked passages of published Atlas content. Without an API key the answer is the passages themselves; with one, a model writes a short answer restricted to those passages and must cite them. Citations are registry sources attached to the retrieved records, so they cannot be invented. Retrieved text is treated as data, not instructions.

## Research index

Publications are retrieved from OpenAlex by ten fixed topic queries (2005 onward) and ranked by citation count. This is a bibliographic convenience, not a systematic review: some highly cited results are only loosely related to the water sector, and inclusion is not endorsement.
